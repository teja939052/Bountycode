from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from pathlib import Path
import json,secrets
from backend.workshop_store import WorkshopStore
from backend.workshop import inventory
store=WorkshopStore();root=Path(__file__).parent/'frontend'
class Handler(BaseHTTPRequestHandler):
 def reply(self,status,data,mime='application/json'):
  if not isinstance(data,bytes):data=json.dumps(data).encode()
  self.send_response(status);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(data)
 def do_GET(self):
  files={'/':('index.html','text/html'),'/workshop.js':('workshop.js','text/javascript'),'/workshop.css':('workshop.css','text/css')}
  if self.path not in files:return self.reply(404,{'error':'Not found'})
  f,m=files[self.path];self.reply(200,(root/f).read_bytes(),m)
 def do_POST(self):
  try:
   if self.headers.get('Origin') not in (None,'http://127.0.0.1:8770'):return self.reply(403,{'error':'Origin rejected'})
   n=int(self.headers.get('Content-Length','0'));assert 0<n<=8192
   b=json.loads(self.rfile.read(n))
   if self.path=='/workshop/catalog':v={'lessons':inventory()}
   elif self.path=='/workshop/start':v=store.create('local',b['lesson'],secrets.randbits(32))
   elif self.path=='/workshop/action':v=store.action('local',b['session'],b['action'],b.get('value'),b['idempotency_key'])
   else:return self.reply(404,{'error':'Not found'})
   self.reply(200,v)
  except (ValueError,KeyError,TypeError,AssertionError) as e:self.reply(400,{'error':str(e)})
if __name__=='__main__':print('Local draft workshop: http://127.0.0.1:8770',flush=True);ThreadingHTTPServer(('127.0.0.1',8770),Handler).serve_forever()
