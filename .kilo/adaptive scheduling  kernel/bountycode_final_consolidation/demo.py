"""Loopback-only local demo. NOT production authentication or a compiler sandbox."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import argparse,json,mimetypes,secrets
from backend import journey
from backend.workshop_store import WorkshopStore
BASE=Path(__file__).resolve().parent/'frontend'
FILES={'index.html','app.js','curriculum.js','curriculum.css','registry.js','studio.js','studio.css','spatial.js'}

def make_server(port=8772):
    store=WorkshopStore(start_fn=journey.start,act_fn=journey.act,view_fn=journey.view,limit=600,ttl=1800)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def send_json(self,status,data):
            raw=json.dumps(data,ensure_ascii=False,allow_nan=False).encode();self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Content-Length',str(len(raw)));self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(raw)
        def do_GET(self):
            name=self.path.split('?',1)[0].lstrip('/') or 'index.html'
            if name not in FILES:self.send_error(404);return
            raw=(BASE/name).read_bytes();self.send_response(200);self.send_header('Content-Type',mimetypes.guess_type(name)[0] or 'text/plain');self.send_header('Content-Length',str(len(raw)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.end_headers();self.wfile.write(raw)
        def do_POST(self):
            # Prevent cross-origin requests to the local process; actual repo adapter uses real auth.
            origin=self.headers.get('Origin')
            if origin and origin!=f'http://127.0.0.1:{self.server.server_port}':self.send_json(403,{'error':'Origin denied'});return
            try:
                size=int(self.headers.get('Content-Length','0'))
                if not 0<size<=8192:raise ValueError('Invalid request length')
                data=json.loads(self.rfile.read(size));owner=self.headers.get('X-Preview-Test-Owner','local-preview')
                if self.path=='/api/journey/catalog':out=journey.catalog()
                elif self.path=='/api/journey/start':out=store.create(owner,data['selection'],secrets.randbits(32))
                elif self.path=='/api/journey/view':out=store.read(owner,data['session'])
                elif self.path=='/api/journey/action':out=store.action(owner,data['session'],data['action'],data['value'],data['idempotency_key'])
                else:self.send_json(404,{'error':'Not found'});return
                self.send_json(200,out)
            except KeyError:self.send_json(404,{'error':'Session or input not found'})
            except (ValueError,TypeError) as exc:self.send_json(409 if 'conflict' in str(exc).lower() else 400,{'error':str(exc)})
    server=ThreadingHTTPServer(('127.0.0.1',port),Handler);server.preview_store=store;return server
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8772);server=make_server(p.parse_args().port);print(f'Local draft preview: http://127.0.0.1:{server.server_port}',flush=True);server.serve_forever()
