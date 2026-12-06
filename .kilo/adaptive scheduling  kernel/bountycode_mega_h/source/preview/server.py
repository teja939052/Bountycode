"""Local editorial preview, deliberately not a deployable/authenticated server."""
import argparse,json,sys,threading
from pathlib import Path
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend/app/services/learning_studio'))
from discovery_g import Catalog,DiscoveryError,StaleRevision
CAT=Catalog.load(ROOT/'backend/app/data/intake/experience_v1/mega_g')
FILES={'/':(ROOT/'preview/index.html','text/html; charset=utf-8'),'/app.mjs':(ROOT/'preview/app.mjs','text/javascript; charset=utf-8')}
for n,t in [('studio.mjs','text/javascript'),('discovery.mjs','text/javascript'),('studio.css','text/css')]:FILES['/'+n]=(ROOT/'frontend/src/components/bc2/mega_g'/n,t+'; charset=utf-8')
SESSIONS={};LOCK=threading.RLock();USER='local-editor'
class Handler(BaseHTTPRequestHandler):
 def send(self,code,data,typ):
  self.send_response(code); self.send_header('Content-Type',typ); self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'");self.end_headers();self.wfile.write(data)
 def js(self,code,obj): self.send(code,json.dumps(obj,ensure_ascii=False).encode(),'application/json; charset=utf-8')
 def host_ok(self):return self.headers.get('Host')==f'127.0.0.1:{self.server.server_port}'
 def do_GET(self):
  if not self.host_ok():return self.js(403,{'error':'Use the printed loopback address.'})
  try:
   if self.path in FILES:
    p,typ=FILES[self.path];return self.send(200,p.read_bytes(),typ)
   if self.path=='/api/missions':return self.js(200,CAT.list(preview=True))
   if self.path.startswith('/api/session/'):
    with LOCK:
     s=SESSIONS.get(self.path.removeprefix('/api/session/'))
     if not s:return self.js(404,{'error':'Session missing. Restart the mission.'})
     return self.js(200,CAT.view(s,USER))
   return self.js(404,{'error':'Not found'})
  except DiscoveryError as e:return self.js(400,{'error':str(e)})
 def do_POST(self):
  if not self.host_ok() or self.headers.get('Origin') not in (None,f'http://127.0.0.1:{self.server.server_port}'):return self.js(403,{'error':'Invalid local origin'})
  if self.headers.get_content_type()!='application/json':return self.js(415,{'error':'JSON required'})
  try:
   length=int(self.headers.get('Content-Length','0'))
   if not 1<=length<=4096:return self.js(413,{'error':'Invalid request size'})
   data=json.loads(self.rfile.read(length));
   if not isinstance(data,dict):raise DiscoveryError('JSON object required')
   with LOCK:
    if self.path=='/api/session':
     if set(data)!={'mission_id'} or not isinstance(data['mission_id'],str):raise DiscoveryError('invalid start')
     if len(SESSIONS)>=1000:raise DiscoveryError('Preview session limit reached. Restart preview.')
     s=CAT.start(data['mission_id'],USER,preview=True)
    elif self.path.startswith('/api/session/'):
     s=SESSIONS.get(self.path.removeprefix('/api/session/'))
     if not s:return self.js(404,{'error':'Session missing. Restart the mission.'})
     if set(data)!={'revision','request_id','action','choice'}:raise DiscoveryError('invalid action fields')
     s=CAT.apply(s,USER,**data)
    else:return self.js(404,{'error':'Not found'})
    SESSIONS[s.id]=s;return self.js(200,CAT.view(s,USER))
  except StaleRevision as e:return self.js(409,{'error':str(e)})
  except (DiscoveryError,ValueError,TypeError,KeyError) as e:return self.js(400,{'error':str(e) if isinstance(e,DiscoveryError) else 'Invalid JSON or action'})
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8765);a=p.parse_args();srv=ThreadingHTTPServer(('127.0.0.1',a.port),Handler);print(f'Local editorial preview: http://127.0.0.1:{srv.server_port}',flush=True);srv.serve_forever()
