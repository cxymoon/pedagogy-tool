import functools
import http.server
import io
import json
from pathlib import Path
import socket
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request,build_opener,ProxyHandler

from pedagogy_tool.web_server import Handler,relay,resolve_target


class RelayTests(unittest.TestCase):
    def test_private_addresses_rejected_and_public_address_pinned(self):
        def address(ip):return [(socket.AF_INET,socket.SOCK_STREAM,6,'',(ip,443))]
        with patch('socket.getaddrinfo',return_value=address('127.0.0.1')):
            with self.assertRaises(ValueError):resolve_target('https://api.example/v1')
        with patch('socket.getaddrinfo',return_value=address('93.184.216.34')):
            u,port,ip,path=resolve_target('https://api.example/v1')
            self.assertEqual((u.hostname,port,ip,path),('api.example',443,'93.184.216.34','/v1/chat/completions'))
        for url in ['file:///etc/passwd','http://api.example/v1','https://key@api.example/v1','https://api.example/v1?key=secret']:
            with self.assertRaises(ValueError):resolve_target(url)

    def test_local_upstream_forwarding_and_error_redaction(self):
        captured=[]
        class Upstream(http.server.BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def do_POST(self):
                captured.append((self.path,self.headers.get('Authorization'),json.loads(self.rfile.read(int(self.headers['Content-Length'])))))
                response={'choices':[{'message':{'content':'A real local HTTP response.'},'finish_reason':'stop'}]}
                body=json.dumps(response if self.path.startswith('/v1/') else {'error':'echoed-qa-key'}).encode()
                self.send_response(200 if self.path.startswith('/v1/') else 401);self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
        server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Upstream)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            with patch.dict('os.environ',{'PEDAGOGY_RELAY_ALLOW_PRIVATE':'1','PEDAGOGY_ALLOWED_API_HOSTS':''}):
                request={'model':'local-qa','messages':[{'role':'user','content':'test'}],'max_tokens':256}
                status,result=relay(f'http://127.0.0.1:{server.server_port}/v1',request,'qa-key')
                self.assertEqual((status,result['choices'][0]['message']['content']),(200,'A real local HTTP response.'))
                self.assertEqual(captured[0][0],'/v1/chat/completions');self.assertEqual(captured[0][1],'Bearer qa-key')
                self.assertFalse(captured[0][2]['stream'])
                status,result=relay(f'http://127.0.0.1:{server.server_port}/bad',request,'qa-key')
                self.assertEqual(status,401);self.assertNotIn('qa-key',json.dumps(result))
        finally:server.shutdown();server.server_close();thread.join()

    def test_relay_cors_auth_and_static_files(self):
        class Quiet(Handler):
            def log_message(self,*args):pass
        client=build_opener(ProxyHandler({}))
        with tempfile.TemporaryDirectory() as directory:
            Path(directory,'index.html').write_text('local site')
            server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=directory))
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();url=f'http://127.0.0.1:{server.server_port}'
            try:
                with client.open(url) as r:self.assertEqual(r.read(),b'local site')
                body=json.dumps({'base_url':'https://api.example/v1','request':{'model':'qa'}}).encode()
                with patch.dict('os.environ',{'PEDAGOGY_ALLOWED_ORIGINS':'https://project.github.io'}),patch('pedagogy_tool.web_server.relay',return_value=(200,{'choices':[]})) as forwarded:
                    with client.open(Request(url+'/api/chat',method='OPTIONS',headers={'Origin':'https://project.github.io'})) as r:
                        self.assertEqual(r.headers['Access-Control-Allow-Origin'],'https://project.github.io')
                    with self.assertRaises(HTTPError) as context:client.open(Request(url+'/api/chat',data=body,headers={'Origin':'https://bad.example','Authorization':'Bearer qa-key'}))
                    self.assertEqual(context.exception.code,403);forwarded.assert_not_called()
                    with self.assertRaises(HTTPError) as context:client.open(Request(url+'/api/chat',data=body))
                    self.assertEqual(context.exception.code,401)
                    with client.open(Request(url+'/api/chat',data=body,headers={'Origin':'https://project.github.io','Authorization':'Bearer qa-key'})) as r:
                        self.assertEqual(r.status,200);self.assertEqual(r.headers['Cache-Control'],'no-store')
                    forwarded.assert_called_once()
            finally:server.shutdown();server.server_close();thread.join()
