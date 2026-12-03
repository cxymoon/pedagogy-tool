"""Static showcase plus an optional, stateless BYOK chat relay.

The relay forwards one model call. Search runs in the browser; keys are never
stored. Public HTTPS targets are DNS-validated and pinned per request; redirects
and environment proxies are not used. Private targets require a local opt-in.
"""
import functools
import http.client
import http.server
import ipaddress
import json
import os
import socket
import ssl
import threading
from urllib.parse import urlsplit

MAX_BODY=1024*1024
MAX_RESPONSE=8*1024*1024
SLOTS=threading.BoundedSemaphore(4)


def resolve_target(base_url, *, allow_private=False, allowed_hosts=()):
    u=urlsplit(base_url)
    if u.scheme not in ('https','http') or not u.hostname or u.username or u.password or u.query or u.fragment:
        raise ValueError('Invalid API base URL')
    if u.scheme!='https' and not allow_private:
        raise ValueError('The relay requires an HTTPS API URL')
    if allowed_hosts and u.hostname.lower() not in allowed_hosts:
        raise ValueError('API host is not enabled on this relay')
    port=u.port or (443 if u.scheme=='https' else 80)
    addresses=socket.getaddrinfo(u.hostname,port,type=socket.SOCK_STREAM)
    if not addresses:raise ValueError('API host could not be resolved')
    for address in addresses:
        ip=ipaddress.ip_address(address[4][0])
        if not allow_private and not ip.is_global:
            raise ValueError('Private and reserved API addresses are disabled on this relay')
    path=u.path.rstrip('/')
    if not path.endswith('/chat/completions'):path+='/chat/completions'
    return u,port,addresses[0][4][0],path


def relay(base_url,request,key):
    allow_private=os.environ.get('PEDAGOGY_RELAY_ALLOW_PRIVATE')=='1'
    allowed={h.strip().lower() for h in os.environ.get('PEDAGOGY_ALLOWED_API_HOSTS','').split(',') if h.strip()}
    u,port,address,path=resolve_target(base_url,allow_private=allow_private,allowed_hosts=allowed)
    if not isinstance(request,dict) or not isinstance(request.get('model'),str) or not request['model'].strip():
        raise ValueError('A model name is required')
    messages=request.get('messages')
    if not isinstance(messages,list) or not 1<=len(messages)<=100:
        raise ValueError('Invalid messages')
    if any(not isinstance(m,dict) or m.get('role') not in ('system','user','assistant') or not isinstance(m.get('content'),str) for m in messages):
        raise ValueError('Invalid message content')
    payload={k:v for k,v in request.items() if k in ('model','messages','temperature','max_tokens','max_completion_tokens')}
    for field in ('max_tokens','max_completion_tokens'):
        if field in payload and (type(payload[field]) is not int or not 1<=payload[field]<=16384):raise ValueError('Invalid token budget')
    payload['stream']=False
    # Connect to the validated IP, keeping TLS verification and SNI on the hostname.
    connection=http.client.HTTPConnection(u.hostname,port,timeout=180)
    connection.sock=socket.create_connection((address,port),timeout=180)
    if u.scheme=='https':
        try:connection.sock=ssl.create_default_context().wrap_socket(connection.sock,server_hostname=u.hostname)
        except BaseException:connection.close();raise
    try:
        connection.request('POST',path,body=json.dumps(payload).encode(),headers={'Content-Type':'application/json','Authorization':'Bearer '+key,'Accept':'application/json'})
        response=connection.getresponse();data=response.read(MAX_RESPONSE+1)
        if len(data)>MAX_RESPONSE:raise ValueError('API response exceeds relay limit')
        if response.status!=200:
            # Never relay upstream bodies that could echo credentials.
            return response.status,{'error':{'message':'Upstream API request failed','status':response.status}}
        try:result=json.loads(data)
        except (ValueError,UnicodeError):raise ValueError('The API returned invalid JSON') from None
        if not isinstance(result,dict):raise ValueError('The API did not return an object')
        choices=result.get('choices')
        if not isinstance(choices,list) or not choices or not isinstance(choices[0],dict):raise ValueError('Missing completion choice')
        message=choices[0].get('message')
        if not isinstance(message,dict) or not isinstance(message.get('content'),str):raise ValueError('The API did not return chat completion text')
        return 200,result
    finally:connection.close()


class Handler(http.server.SimpleHTTPRequestHandler):
    def origin_allowed(self):
        origin=self.headers.get('Origin')
        if not origin:return True
        allowed={o.strip().rstrip('/') for o in os.environ.get('PEDAGOGY_ALLOWED_ORIGINS','').split(',') if o.strip()}
        host=self.headers.get('Host','')
        return origin in allowed or origin in ('http://'+host,'https://'+host)

    def respond(self,status,data):
        encoded=json.dumps(data).encode();self.send_response(status)
        self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(encoded)))
        self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff')
        origin=self.headers.get('Origin')
        if origin and self.origin_allowed():
            self.send_header('Access-Control-Allow-Origin',origin);self.send_header('Vary','Origin')
            self.send_header('Access-Control-Allow-Methods','POST, OPTIONS');self.send_header('Access-Control-Allow-Headers','Authorization, Content-Type')
        self.end_headers();self.wfile.write(encoded)

    def do_OPTIONS(self):
        if self.path!='/api/chat':self.respond(404,{'error':'Not found'});return
        self.respond(200 if self.origin_allowed() else 403,{})

    def do_POST(self):
        if self.path!='/api/chat':self.respond(404,{'error':'Not found'});return
        if not self.origin_allowed():self.respond(403,{'error':'Origin is not enabled'});return
        auth=self.headers.get('Authorization','')
        if not auth.startswith('Bearer ') or not auth[7:].strip():self.respond(401,{'error':'API key is required'});return
        try:length=int(self.headers.get('Content-Length','0'))
        except ValueError:length=0
        if not 0<length<=MAX_BODY:self.respond(413,{'error':'Invalid request size'});return
        if not SLOTS.acquire(blocking=False):self.respond(429,{'error':'Relay is busy'});return
        try:
            body=json.loads(self.rfile.read(length));status,data=relay(body['base_url'],body['request'],auth[7:].strip())
            self.respond(status,data)
        except (ValueError,KeyError,TypeError):self.respond(400,{'error':'Invalid relay request or disabled API target'})
        except (OSError,http.client.HTTPException):self.respond(502,{'error':'Unable to reach the model API'})
        finally:SLOTS.release()


def serve(directory,host,port):
    with http.server.ThreadingHTTPServer((host,port),functools.partial(Handler,directory=str(directory))) as server:
        print(f'Pedagogy: http://{host}:{port} · optional relay: /api/chat',flush=True)
        server.serve_forever()
