"""Local-only preview. Not a production server or canonical evidence writer."""
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from pathlib import Path
from threading import Lock
import json,secrets
from backend.session import start,act,view
from backend.engine import FAMILIES
ROOT=Path(__file__).parent/'frontend'; SESSIONS={}; LOCK=Lock()
class Handler(BaseHTTPRequestHandler):
    def reply(self,code,data,kind='application/json'):
        if not isinstance(data,bytes):data=json.dumps(data).encode()
        self.send_response(code);self.send_header('Content-Type',kind);self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.end_headers();self.wfile.write(data)
    def do_GET(self):
        files={'/':('index.html','text/html'),'/studio.js':('studio.js','text/javascript'),'/spatial.js':('spatial.js','text/javascript'),'/studio.css':('studio.css','text/css')}
        if self.path in files:
            p,t=files[self.path];self.reply(200,(ROOT/p).read_bytes(),t)
        else:self.reply(404,{'error':'Not found'})
    def do_POST(self):
        try:
            if self.headers.get('Origin') not in (None,'http://127.0.0.1:8769'):return self.reply(403,{'error':'Origin rejected'})
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=8192:return self.reply(400,{'error':'Invalid request size'})
            b=json.loads(self.rfile.read(n));
            with LOCK:
                if self.path=='/api/start':
                    if len(SESSIONS)>=1000:raise ValueError('Preview session limit reached; restart server')
                    sid=secrets.token_urlsafe(24);SESSIONS[sid]=start(b['family'],secrets.randbelow(2**31));result={'session':sid,**view(SESSIONS[sid])}
                elif self.path=='/api/action':
                    sid=b['session'];s=act(SESSIONS[sid],b['action'],b.get('value'));SESSIONS[sid]=s;result={'session':sid,**view(s)}
                else:return self.reply(404,{'error':'Not found'})
            self.reply(200,result)
        except (ValueError,KeyError,TypeError) as e:self.reply(400,{'error':str(e)})
if __name__=='__main__':
    print('BountyCode Studio preview: http://127.0.0.1:8769',flush=True);ThreadingHTTPServer(('127.0.0.1',8769),Handler).serve_forever()
