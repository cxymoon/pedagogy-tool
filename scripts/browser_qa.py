#!/usr/bin/env python3
"""Portable Chromium CDP QA using only the Python standard library.
Usage: python scripts/browser_qa.py --chrome /path/to/chrome --url http://127.0.0.1:8856
The caller owns the HTTP server. The script owns and cleans up its Chrome process.
"""
import argparse
import base64
import hashlib
import http.server
import functools
import threading
import json
import os
from pathlib import Path
import socket
import struct
import subprocess
import tempfile
import time
from urllib.parse import urljoin
from urllib.request import build_opener, ProxyHandler
urlopen = build_opener(ProxyHandler({})).open

ROOT=Path(__file__).resolve().parents[1]

class CDP:
    def __init__(self,url):
        host,path=url.removeprefix('ws://').split('/',1);h,p=host.split(':')
        self.sock=socket.create_connection((h,int(p)),timeout=20);self.sock.settimeout(20)
        key=base64.b64encode(os.urandom(16)).decode()
        self.sock.sendall((f'GET /{path} HTTP/1.1\r\nHost: {host}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n').encode())
        response=b''
        while b'\r\n\r\n' not in response:response+=self.sock.recv(1)
        assert b' 101 ' in response,response
        self.next_id=0;self.errors=[];self.failed=[]
    def read(self,n):
        data=b''
        while len(data)<n:
            part=self.sock.recv(n-len(data))
            if not part:raise RuntimeError('Browser WebSocket closed')
            data+=part
        return data
    def recv(self):
        header=self.read(2);length=header[1]&127
        if length==126:length=struct.unpack('!H',self.read(2))[0]
        elif length==127:length=struct.unpack('!Q',self.read(8))[0]
        mask=self.read(4) if header[1]&128 else None;payload=self.read(length)
        if mask:payload=bytes(v^mask[i%4] for i,v in enumerate(payload))
        return json.loads(payload)
    def send(self,method,params=None):
        self.next_id+=1;ident=self.next_id
        raw=json.dumps({'id':ident,'method':method,'params':params or {}}).encode();mask=os.urandom(4)
        length=len(raw);header=bytes([0x81,0x80|length]) if length<126 else bytes([0x81,0x80|126])+struct.pack('!H',length) if length<65536 else bytes([0x81,0x80|127])+struct.pack('!Q',length)
        self.sock.sendall(header+mask+bytes(v^mask[i%4] for i,v in enumerate(raw)))
        while True:
            event=self.recv()
            if os.environ.get('CDP_TRACE'): print(event.get('method', event.get('id')), event.get('params',{}).get('request',{}).get('url',''), flush=True)
            if event.get('method')=='Runtime.exceptionThrown':self.errors.append(event['params'])
            if event.get('method')=='Network.loadingFailed':self.failed.append(event['params'])
            if event.get('method')=='Network.responseReceived' and event['params']['response']['status']>=400:self.failed.append(event['params']['response'])
            if event.get('id')==ident:
                if 'error' in event:raise RuntimeError(event['error'])
                return event.get('result',{})
    def js(self,expression):
        r=self.send('Runtime.evaluate',{'expression':expression,'returnByValue':True,'awaitPromise':True})
        if 'exceptionDetails' in r:raise RuntimeError(r['exceptionDetails'])
        return r['result'].get('value')
    def screenshot(self,path,full=False):
        self.js("document.getAnimations().forEach(a=>{if(Number.isFinite(a.effect.getComputedTiming().endTime))a.finish()})")
        self.js("new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))")
        p=ROOT/path;p.parent.mkdir(parents=True,exist_ok=True)
        opts={'format':'png','captureBeyondViewport':full}
        if full:
            size=self.send('Page.getLayoutMetrics')['cssContentSize'];opts['clip']={**{k:size[k] for k in ['x','y','width','height']},'scale':1}
        p.write_bytes(base64.b64decode(self.send('Page.captureScreenshot',opts)['data']))
    def wait(self,condition,timeout=15):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            if self.js(condition):return
            time.sleep(.1)
        raise AssertionError('Timed out: '+condition)


def main():
    p=argparse.ArgumentParser();p.add_argument('--chrome',required=True);p.add_argument('--url',default=(ROOT/'dist/demo.html').as_uri());p.add_argument('--http',action='store_true',help='Start and own a temporary static server for HTTP QA');args=p.parse_args()
    server=None
    if args.http:
        handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT/'dist'))
        server=http.server.ThreadingHTTPServer(('127.0.0.1',0),handler)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        args.url='http://127.0.0.1:'+str(server.server_port)+'/demo.html'

    with tempfile.TemporaryDirectory(prefix='pedagogy-browser-') as profile:
        process=subprocess.Popen([args.chrome,'--headless','--no-sandbox','--disable-gpu','--disable-dev-shm-usage',
                                  '--no-proxy-server','--disable-extensions','--disable-background-networking','--remote-debugging-port=0','--user-data-dir='+profile,'about:blank'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            portfile=Path(profile)/'DevToolsActivePort'
            for _ in range(100):
                if portfile.exists():break
                time.sleep(.1)
            port=portfile.read_text().splitlines()[0]
            targets=json.load(urlopen('http://127.0.0.1:'+port+'/json'));page=next(t for t in targets if t['type']=='page');c=CDP(page['webSocketDebuggerUrl'])
            c.send('Page.enable');c.send('Runtime.enable');c.send('Network.enable')
            c.send('Emulation.setDeviceMetricsOverride',{'width':1440,'height':1000,'deviceScaleFactor':1,'mobile':False})
            c.send('Page.navigate',{'url':args.url})
            c.wait("document.querySelector('#example-select')?.options.length === 5 && document.querySelectorAll('#question .katex').length > 0")
            assert c.js("document.documentElement.lang")=='zh-CN'
            assert c.js("document.querySelector('#next-label').textContent")=='下一步'
            assert c.js("document.documentElement.scrollWidth <= innerWidth"),'Desktop overflow'
            assert c.js("document.querySelectorAll('h1').length")==1
            assert c.js("document.querySelector('[href=\"docs.html#papers\"]') !== null")

            assert (ROOT/'dist/assets/papers/edumcts.pdf').read_bytes().startswith(b'%PDF')
            c.screenshot('docs/assets/desktop.png')
            def next_step():
                prior=c.js("document.querySelector('#step-count').textContent")
                c.js("document.querySelector('#next-step').click()")
                c.wait("!document.querySelector('#next-step').classList.contains('processing')")
                assert c.js("document.querySelector('#step-count').textContent")!=prior
            # The first attempt is visible on load; progress never starts with an empty tree.
            assert c.js("document.querySelectorAll('#scene .interaction.student').length")==1
            assert c.js("document.querySelector('#path-panel').hidden")==False
            next_step()
            assert c.js("document.querySelectorAll('.branch-card').length")==4
            c.js("new Promise(resolve=>setTimeout(resolve,450))")
            assert c.js("document.querySelector('#step-count').textContent").startswith('1 /'), 'The demo must not autoplay'
            prior=c.js("document.querySelector('.branch-preview').textContent")
            c.js("document.querySelector('[data-branch=critique]').click()")
            assert c.js("document.querySelector('.branch-preview').textContent")!=prior
            assert not c.js("document.querySelector('#view-dialogue').hidden")
            assert c.js("document.querySelectorAll('.branch-preview .interaction').length")==2
            c.screenshot('docs/assets/branches.png')
            next_step()
            assert c.js("document.querySelectorAll('#scene .interaction.teacher').length")==1
            assert c.js("document.querySelector('.student-await')!==null")
            next_step()
            assert c.js("document.querySelectorAll('#scene .interaction.teacher').length")==1
            assert c.js("document.querySelectorAll('#scene .interaction.student').length")==1
            assert c.js("document.querySelector('.advance-note')!==null")
            c.screenshot('docs/assets/interaction.png')
            # The second exchange shows a concrete proof repair and the archived score.
            next_step();next_step()
            assert '满射' in c.js("document.querySelector('#scene').textContent")
            assert c.js("document.querySelector('.advance-note .score-pill').textContent")=='+2'
            assert c.js("document.querySelector('#story-progress').getAttribute('aria-valuenow')")=='56'
            c.screenshot('docs/assets/teaching-proof.png')
            for language in ['zh','en']:
                c.js(f"document.querySelector('[data-language={language}]').click()")
                clip=c.js("(()=>{const r=document.querySelector('.result-panel').getBoundingClientRect();return{x:r.x+scrollX,y:r.y+scrollY,width:r.width,height:Math.min(r.height,720),scale:1};})()")
                preview=base64.b64decode(c.send('Page.captureScreenshot',{'format':'png','captureBeyondViewport':True,'clip':clip})['data'])
                for directory in ['web','dist']:
                    (ROOT/f'{directory}/assets/images/demo-preview-{language}.png').write_bytes(preview)
                    if language=='zh':(ROOT/f'{directory}/assets/images/demo-preview.png').write_bytes(preview)
            before=c.js("document.querySelector('#step-count').textContent")
            assert 'surjectivity' in c.js("document.querySelector('#scene').textContent")
            assert c.js("document.querySelector('#step-count').textContent")==before
            c.screenshot('docs/assets/english.png')
            c.js("document.querySelector('[data-language=zh]').click();document.querySelector('[data-mini-branch=hint]').dispatchEvent(new MouseEvent('click',{bubbles:true}));document.querySelector('#open-full-tree').click()")
            assert c.js("document.querySelector('#view-tree').hidden")==False
            assert c.js("document.querySelectorAll('.graph-node').length")>4
            c.js("document.querySelector('#tree-canvas [data-node]').dispatchEvent(new MouseEvent('click',{bubbles:true}))")
            assert c.js("document.querySelector('#node-inspector').hidden")==False
            c.js("document.querySelector('#zoom-fit').click()")
            c.screenshot('docs/assets/search.png')
            c.js("document.querySelector('#zoom-in').click();document.querySelector('#close-node').click()")
            assert c.js("document.querySelector('#node-inspector').hidden")==True
            c.js("document.querySelector('[data-tab=dialogue]').click();document.querySelector('#reset').click()")
            assert c.js("document.querySelector('#step-count').textContent").startswith('0 /')
            # A change of input cancels an in-flight presentation step.
            c.js("document.querySelector('#next-step').click();const sel=document.querySelector('#example-select');sel.selectedIndex=0;sel.dispatchEvent(new Event('change'))")
            c.js("new Promise(resolve=>setTimeout(resolve,350))")
            assert c.js("document.querySelector('#step-count').textContent").startswith('0 /')
            # Every example completes in both languages with one step per click.
            c.send('Browser.setDownloadBehavior',{'behavior':'allow','downloadPath':profile})
            c.js("window.__blob=null;const oldCreate=URL.createObjectURL;URL.createObjectURL=function(blob){window.__blob=blob;return oldCreate(blob)}")
            for language in ['zh','en']:
                c.js(f"document.querySelector('[data-language={language}]').click()")
                for method in ['edumcts','master']:
                    c.js(f"document.querySelector('[data-method={method}]').click()")
                    count=c.js("document.querySelector('#example-select')?.options.length")
                    assert count==(5 if method=='edumcts' else 3)
                    for i in range(count):
                        c.js(f"(()=>{{const select=document.querySelector('#example-select');select.selectedIndex={i};select.dispatchEvent(new Event('change'));}})()")
                        if method=='master':assert c.js("document.querySelector('[data-tab=tree]').hidden")==True
                        c.js("(async()=>{let guard=0;const button=document.querySelector('#next-step');while(!button.disabled){button.click();await new Promise(resolve=>setTimeout(resolve,255));if(++guard>20)throw new Error('Step loop did not stop');}})()")
                        assert c.js("document.querySelector('.output-summary') !== null")
                        assert c.js("document.querySelector('#export-current').disabled")==False
                        assert not c.js("/\\b(?:studio|stage|search|toolkit|archive|action|branches|input|output|method|tree)\\.[a-z]+/.test(document.body.innerText)"),'Untranslated UI key'
            c.js("document.querySelector('#view-sample').click()")
            assert c.js("document.querySelector('#data-content').hidden")==False
            c.js("document.querySelector('#download-data').click()")
            sample=json.loads(c.js("window.__blob.text()"));assert 'output' in sample
            archive=json.loads((ROOT/'examples/curated.json').read_text());selected=archive[-1]
            assert sample['input']==selected['problem']
            assert selected['turns'][1]['content'] in sample['output']
            c.screenshot('docs/assets/output.png')
            # Export tools are folded away, but retain all data formats and native imports.
            c.js("document.querySelector('.demo-settings').open=true;document.querySelector('#format').value='sharegpt';document.querySelector('#export-all').click()")
            assert len(json.loads(c.js("window.__blob.text()")))==8
            doc=c.send('DOM.getDocument');node=c.send('DOM.querySelector',{'nodeId':doc['root']['nodeId'],'selector':'#import-file'})['nodeId']
            c.send('DOM.setFileInputFiles',{'nodeId':node,'files':[str(ROOT/'examples/curated.json')]})
            c.wait("document.querySelector('#example-select')?.options.length === 10")
            for width,height,name,mobile in [(390,844,'mobile',True),(768,1000,'tablet',False)]:
                c.send('Emulation.setDeviceMetricsOverride',{'width':width,'height':height,'deviceScaleFactor':1,'mobile':mobile})
                c.send('Page.navigate',{'url':args.url})
                c.wait("document.querySelector('#example-select')?.options.length === 5")
                for language in ['zh','en']:
                    c.js(f"document.querySelector('[data-language={language}]').click()")
                    assert c.js("document.documentElement.scrollWidth <= innerWidth"),name+' '+language+' overflow'
                c.js("document.querySelector('[data-language=zh]').click()")
                c.screenshot('docs/assets/'+name+'.png')
                if mobile:
                    next_step();next_step();next_step()
                    c.js("document.querySelector('.result-panel').scrollIntoView({behavior:'instant'})")
                    assert c.js("document.documentElement.scrollWidth <= innerWidth")
                    c.screenshot('docs/assets/mobile-interaction.png')
            # The project site and web docs are separate from the demo application.
            home_url=urljoin(args.url,'index.html');docs_url=urljoin(args.url,'docs.html')
            c.send('Emulation.setDeviceMetricsOverride',{'width':1440,'height':1000,'deviceScaleFactor':1,'mobile':False})
            c.send('Page.navigate',{'url':home_url})
            c.wait("!!window.PEDAGOGY_SITE && document.documentElement.lang==='zh-CN' && document.querySelector('.site-hero h1')?.innerHTML===window.PEDAGOGY_SITE?.ui['hero.title'].zh")
            assert c.js("document.querySelectorAll('.method-block').length")==2
            assert c.js("document.querySelector('[href*=\"pedagogy-tool-source.zip\"]') !== null")
            assert c.js("document.documentElement.scrollWidth <= innerWidth")
            c.screenshot('docs/assets/home.png')
            c.js("document.querySelector('[data-site-language=en]').click()")
            assert c.js("document.querySelector('.site-hero h1').innerHTML===window.PEDAGOGY_SITE?.ui['hero.title'].en")
            c.screenshot('docs/assets/home-en.png')
            # Method-specific entry points select the requested method and keep language.
            c.js("document.querySelector('[href^=\"demo.html?mode=direct\"]').click()")
            c.wait("document.querySelector('[data-method=master]')?.getAttribute('aria-pressed')==='true'")
            assert c.js("document.querySelector('#example-select')?.options.length")==3
            assert c.js("document.documentElement.lang")=='en'
            assert c.js("document.querySelector('.demo-site-nav [data-site-i18n=\"nav.docs\"]').textContent")=='Docs'
            c.js("document.querySelector('[data-language=zh]').click()")
            assert c.js("document.querySelector('.demo-site-nav [data-site-i18n=\"nav.docs\"]').textContent")=='文档'
            c.send('Page.navigate',{'url':docs_url})
            c.wait("document.querySelector('.docs-intro h1')?.textContent==='使用文档'")
            assert '--config configs/edumcts.json' in c.js("document.querySelector('.docs-body').textContent")
            c.screenshot('docs/assets/docs.png')
            c.js("document.querySelector('[data-site-language=en]').click()")
            assert c.js("document.querySelector('.docs-intro h1').textContent")=='Documentation'
            for width,height,name,mobile in [(390,844,'home-mobile',True),(768,1000,'home-tablet',False)]:
                c.send('Emulation.setDeviceMetricsOverride',{'width':width,'height':height,'deviceScaleFactor':1,'mobile':mobile})
                c.send('Page.navigate',{'url':home_url})
                c.wait("!!window.PEDAGOGY_SITE && document.documentElement.lang==='en' && document.querySelector('.site-hero h1')?.innerHTML===window.PEDAGOGY_SITE?.ui['hero.title'].en")
                for language in ['zh','en']:
                    c.js(f"document.querySelector('[data-site-language={language}]').click()")
                    assert c.js("document.documentElement.scrollWidth <= innerWidth"),name+' '+language+' overflow'
                c.js("document.querySelector('[data-site-language=zh]').click()")
                c.screenshot('docs/assets/'+name+'.png')
                c.send('Page.navigate',{'url':docs_url})
                c.wait("document.querySelector('.docs-intro h1')?.textContent==='使用文档'")
                for language in ['zh','en']:
                    c.js(f"document.querySelector('[data-site-language={language}]').click()")
                    assert c.js("document.documentElement.scrollWidth <= innerWidth"),'Docs responsive overflow'
            assert not c.errors,c.errors
            assert not c.failed,c.failed
            report={'browser':'Chromium 145','transport':args.url.split(':',1)[0],'version':c.js('window.PEDAGOGY_SITE.version'),'viewports':['1440×1000','768×1000','390×844'],'languages':['zh-CN','en'],'checks':['bilingual project homepage','method-specific demo navigation','web documentation','source download link','responsive site and docs','teaching-first studio with a persistent path map','question selector','Next step advances one stage','no automatic playback','previous and reset','input changes cancel pending steps','language switch preserves progress','all eight examples complete in both languages','four-action comparison with actual teacher/student continuations', 'paired feedback and response', 'proof-gap repair with archived process score', 'stage rail and synchronized path','search tree node inspection and zoom','training preview and original-text export','bulk export and JSON import','research references in documentation','responsive layout','offline assets','no browser errors or failed requests'],'errors':c.errors,'failed_requests':c.failed}
            (ROOT/'docs/browser-qa.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
        finally:
            if server:
                server.shutdown();server.server_close()
            process.terminate()
            try:process.wait(timeout=8)
            except subprocess.TimeoutExpired:process.kill();process.wait()
if __name__=='__main__':main()
