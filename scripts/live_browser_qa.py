#!/usr/bin/env python3
"""Exercise browser generation with intercepted HTTP fixtures, never a paid API."""
import argparse
import json
import subprocess
import tempfile
import time
from pathlib import Path
from browser_qa import CDP,urlopen,ROOT

FIXTURE=r'''(()=>{
window.qaRequests=[];window.qaFail=false;window.qaInvalid=false;window.qaDelay=false;window.qaEarly=false;window.qaWrong=false;
window.fetch=async(url,options)=>{
  const body=JSON.parse(options.body),request=body.request||body;
  window.qaRequests.push({url,body,authorization:options.headers.Authorization});
  if(window.qaDelay)await new Promise((resolve,reject)=>{const timer=setTimeout(resolve,3000);options.signal.addEventListener('abort',()=>{clearTimeout(timer);reject(new DOMException('Aborted','AbortError'));},{once:true});});
  if(window.qaFail)return new Response(JSON.stringify({error:'DO NOT RENDER qa-not-a-secret'}),{status:401});
  const system=request.messages[0].content,P=window.PEDAGOGY_PROMPTS;
  let content='Which inverse operation isolates x?';
  if(system===P.student)content=window.qaEarly?'Subtract 2: x=3. FINAL ANSWER: 3':'Let the unknown be x. Apply the inverse operation to x + 2 = 5.';
  if(system===P.directStudent)content='My first attempt: x = 7.';
  if(system===P.directRevision||system===P.rollout)content='Subtract 2 from both sides: x = 3. Check: 3 + 2 = 5. FINAL ANSWER: 3';
  if(system===P.progress)content=window.qaInvalid?'invalid JSON':JSON.stringify({progress:1,reason:'A useful inverse-operation step.'});
  if(system===P.verifier)content=JSON.stringify({correct:!window.qaWrong,reason:'A test-fixture verification judgment.'});
  return new Response(JSON.stringify({choices:[{message:{content},finish_reason:'stop'}],usage:{total_tokens:25}}),{status:200,headers:{'Content-Type':'application/json'}});
};return true;})()'''


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--chrome',required=True);args=parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='pedagogy-live-qa-') as profile:
        process=subprocess.Popen([args.chrome,'--headless','--no-sandbox','--disable-gpu','--disable-dev-shm-usage','--no-proxy-server','--disable-extensions','--disable-background-networking','--remote-debugging-port=0','--user-data-dir='+profile,'about:blank'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            portfile=Path(profile)/'DevToolsActivePort'
            for _ in range(100):
                if portfile.exists():break
                time.sleep(.1)
            port=portfile.read_text().splitlines()[0];targets=json.load(urlopen('http://127.0.0.1:'+port+'/json'))
            c=CDP(next(t for t in targets if t['type']=='page')['webSocketDebuggerUrl']);c.send('Page.enable');c.send('Runtime.enable');c.send('Network.enable')
            c.send('Emulation.setDeviceMetricsOverride',{'width':1440,'height':1000,'deviceScaleFactor':1,'mobile':False})
            c.send('Page.navigate',{'url':(ROOT/'dist/live.html').as_uri()});c.wait("!!window.PedagogyLive && document.querySelector('#run').textContent.length>0")
            assert c.js("document.querySelector('h1').textContent")== '输入问题，生成教学轨迹。'
            assert c.js("document.documentElement.scrollWidth<=innerWidth")
            c.screenshot('docs/assets/live.png')
            c.js("document.querySelector('[data-site-language=en]').click()")
            assert 'Your question' in c.js("document.querySelector('h1').textContent")
            c.screenshot('docs/assets/live-en.png')
            # Loading reviewed questions fills inputs only; no model request starts.
            c.js(FIXTURE)
            assert c.js("document.querySelectorAll('#challenge-select option').length")==7
            c.js("document.querySelector('#api-key').value='qa-not-a-secret';document.querySelector('#model').value='qa-fixture';document.querySelector('#api-url').value='https://api.example/v1';document.querySelector('#challenge-select').value='tetrahedron';document.querySelector('#challenge-select').dispatchEvent(new Event('change'));document.querySelector('#challenge-profile').value='original';document.querySelector('#load-challenge').click()")
            assert c.js("window.qaRequests.length")==0
            assert 'tetrahedron' in c.js("document.querySelector('#problem').value")
            assert c.js("document.querySelector('#rollouts').value")=='20'
            assert c.js("document.querySelector('#depth').value")=='10'
            assert c.js("document.querySelector('[name=mode]:checked').value")=='tree'
            assert c.js("document.querySelector('#api-key').value")=='qa-not-a-secret'
            assert c.js("document.querySelector('#live-download').disabled")
            assert '20/20' in c.js("document.querySelector('#challenge-stats').textContent")
            c.js("document.querySelector('#challenge-language').value='zh';document.querySelector('#challenge-with-reference').checked=false;document.querySelector('#challenge-profile').value='quick';document.querySelector('#load-challenge').click()")
            assert '正四面体' in c.js("document.querySelector('#problem').value")
            assert c.js("document.querySelector('#reference').value")==''
            assert c.js("document.querySelector('#rollouts').value")=='8'
            assert c.js("document.querySelector('#depth').value")=='4'
            c.js("document.querySelector('[data-site-language=zh]').click()")
            assert c.js("document.querySelector('#challenge-select').value")=='tetrahedron'
            assert c.js("document.querySelector('#api-key').value")=='qa-not-a-secret'
            assert c.js("window.qaRequests.length")==0
            # Shareable links select only public IDs/budgets; they never generate.
            c.send('Page.navigate',{'url':(ROOT/'dist/live.html').as_uri()+'?mode=tree&challenge=positive-recurrence&profile=original'})
            c.wait("document.querySelector('#challenge-select')?.value==='positive-recurrence' && document.querySelector('#problem').value.length>0")
            assert c.js("document.querySelector('#depth').value")=='10'
            assert c.js("document.querySelector('#api-key').value")==''
            assert c.js("document.querySelector('#live-download').disabled")
            c.send('Page.navigate',{'url':(ROOT/'dist/live.html').as_uri()+'?challenge=tetrahedron&profile=invalid'})
            c.wait("document.querySelector('#challenge-select')?.value==='tetrahedron' && document.querySelector('#problem').value.length>0")
            assert c.js("document.querySelector('#rollouts').value")=='8'
            c.send('Page.navigate',{'url':(ROOT/'dist/live.html').as_uri()})
            c.wait("!!window.PedagogyLive && document.querySelector('#run').textContent.length>0")
            c.js("document.querySelector('[data-site-language=en]').click()")
            c.js(FIXTURE)
            c.js("document.querySelector('#api-url').value='https://api.example/v1';document.querySelector('#api-key').value='qa-not-a-secret';document.querySelector('#model').value='qa-fixture';document.querySelector('#problem').value='Solve x + 2 = 5.';document.querySelector('#reference').value='3';")
            c.js("document.querySelector('#run').click()")
            c.wait("document.querySelector('#run-state').textContent==='Complete'")
            assert c.js("window.qaRequests.length")==4
            assert c.js("document.querySelectorAll('.live-turn').length")==3
            assert c.js("window.qaRequests.every(r=>r.url==='https://api.example/v1/chat/completions'&&r.authorization==='Bearer qa-not-a-secret')")
            c.js("document.querySelector('[data-live-tab=data]').click()")
            native=c.js("JSON.parse(document.querySelector('#live-preview').textContent)[0]")
            assert native['method']=='master' and native['provenance']['retained'] and native['search']['llm_calls']==4
            assert 'qa-not-a-secret' not in json.dumps(native)
            for fmt in ['alpaca','sharegpt','markdown','native']:
                c.js(f"document.querySelector('#live-format').value='{fmt}';document.querySelector('#live-format').dispatchEvent(new Event('change'))")
                text=c.js("document.querySelector('#live-preview').textContent")
                assert 'x + 2 = 5' in text and 'qa-not-a-secret' not in text
            c.js("document.querySelector('[name=mode][value=tree]').checked=true;document.querySelector('#rollouts').value=8;document.querySelector('#depth').value=3;document.querySelector('#run').click()")
            c.wait("document.querySelector('#run-state').textContent==='Complete'")
            c.js("document.querySelector('[data-live-tab=data]').click()")
            result=c.js("JSON.parse(document.querySelector('#live-preview').textContent)[0]")
            assert result['method']=='edumcts' and result['search']['total_rollouts']==8
            assert sum(s['visits'] for s in result['search']['root_action_stats'].values())==8
            assert set(result['search']['root_action_stats'])=={'self','hint','critique','socratic'}
            assert result['search']['correct_rate']==1 and result['provenance']['retained']
            for n in result['tree']:
                if n['parent_id']:assert any(p['node_id']==n['parent_id'] for p in result['tree'])
            c.js("document.querySelector('[data-live-tab=tree]').click();document.querySelector('#live-graph [data-node]').dispatchEvent(new MouseEvent('click',{bubbles:true}))")
            assert not c.js("document.querySelector('#live-node').hidden")
            # Switching questions clears the previous result and keeps API settings.
            old_calls=c.js("window.qaRequests.length")
            c.js("document.querySelector('#challenge-select').value='weighted-hemisphere';document.querySelector('#challenge-select').dispatchEvent(new Event('change'));document.querySelector('#load-challenge').click()")
            assert c.js("window.qaRequests.length")==old_calls
            assert c.js("document.querySelector('#live-preview').textContent")==''
            assert c.js("document.querySelectorAll('.live-turn').length")==0
            assert c.js("document.querySelector('#live-graph').children.length")==0
            assert c.js("document.querySelector('#live-verdict').hidden")
            assert c.js("document.querySelector('#live-download').disabled")
            assert c.js("document.querySelector('#api-key').value")=='qa-not-a-secret'
            c.js("document.querySelector('#problem').value='Solve x + 2 = 5.';document.querySelector('#reference').value='3'")
            # A completed but rejected run is visible and marked non-retained.
            c.js("window.qaWrong=true;document.querySelector('#rollouts').value=1;document.querySelector('#reference').value='';document.querySelector('#run').click()")
            c.wait("document.querySelector('#run-state').textContent==='Complete'")
            c.js("document.querySelector('[data-live-tab=data]').click()")
            rejected=c.js("JSON.parse(document.querySelector('#live-preview').textContent)[0]")
            assert not rejected['provenance']['retained'] and rejected['search']['correct_rate']==0
            assert rejected['provenance']['verification']=='model judgment without reference'
            c.js("window.qaWrong=false")
            # A malformed evaluator is an execution failure, never a positive label.
            c.js("window.qaInvalid=true;document.querySelector('#run').click()")
            c.wait("document.querySelector('#run-state').textContent==='Failed'")
            assert c.js("document.querySelector('#live-download').disabled")
            assert 'invalid' in c.js("document.querySelector('#live-error').textContent")
            c.js("window.qaInvalid=false;window.qaFail=true;document.querySelector('#run').click()")
            c.wait("document.querySelector('#run-state').textContent==='Failed'")
            assert 'qa-not-a-secret' not in c.js("document.body.textContent")
            # Stop aborts the in-flight fetch and disables exporting an incomplete run.
            c.js("window.qaFail=false;window.qaDelay=true;document.querySelector('#run').click();document.querySelector('#cancel').click()")
            c.wait("document.querySelector('#run-state').textContent==='Stopped'")
            assert c.js("document.querySelector('#live-download').disabled")
            # Initial correct completions terminate search without invented rollouts.
            c.js("window.qaDelay=false;window.qaEarly=true;document.querySelector('#run').click()")
            c.wait("document.querySelector('#run-state').textContent==='Complete'")
            c.js("document.querySelector('[data-live-tab=data]').click()")
            early=c.js("JSON.parse(document.querySelector('#live-preview').textContent)[0]")
            assert early['search']['total_rollouts']==0 and len(early['tree'])==1
            # Proxy transport forwards only to the configured relay and never stores a key.
            c.js("document.querySelector('#proxy-url').value='https://relay.example/api/chat';document.querySelector('[name=mode][value=direct]').checked=true;window.qaRequests=[];document.querySelector('#run').click()")
            c.wait("document.querySelector('#run-state').textContent==='Complete'")
            assert c.js("window.qaRequests.every(r=>r.url==='https://relay.example/api/chat'&&r.body.base_url==='https://api.example/v1'&&r.body.request.model==='qa-fixture')")
            assert 'qa-not-a-secret' not in c.js("JSON.stringify({...localStorage,...sessionStorage})")
            for width,height,mobile in [(390,844,True),(768,1000,False)]:
                c.send('Emulation.setDeviceMetricsOverride',{'width':width,'height':height,'deviceScaleFactor':1,'mobile':mobile})
                for lang in ['zh','en']:
                    c.js(f"document.querySelector('[data-site-language={lang}]').click()")
                    assert c.js("document.documentElement.scrollWidth<=innerWidth")
            assert not c.errors,c.errors
            assert not c.failed,c.failed
            report={'version':c.js('window.PEDAGOGY_SITE.version'),'browser':'Chromium 145','api':'intercepted chat-completion fixtures; no paid requests','checks':['six reviewed question inputs and archived counts','original/quick budgets and Chinese question loading','reference opt-out and API-field preservation','deep links never trigger generation','switching questions clears all prior results','browser direct generation','eight-rollout UCT search','all four actions and visit conservation','initial-correct early termination','invalid evaluator fails closed','401 error redaction','cancellation aborts fetch','proxy transport','native/Alpaca/ShareGPT/Markdown exports','no credentials in storage or exports','bilingual responsive interface'],'errors':c.errors,'failed_requests':c.failed}
            (ROOT/'docs/live-browser-qa.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
        finally:
            process.terminate()
            try:process.wait(timeout=8)
            except subprocess.TimeoutExpired:process.kill();process.wait()

if __name__=='__main__':main()
