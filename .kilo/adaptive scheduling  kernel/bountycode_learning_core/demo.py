"""Local-only reference demo. Never deploy this unauthenticated HTTP server."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
from engine import *
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != '/': self.send_error(404); return
        body=Path(__file__).with_name('index.html').read_bytes(); self.send_response(200); self.send_header('Content-Type','text/html; charset=utf-8'); self.end_headers(); self.wfile.write(body)
    def do_POST(self):
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=8192: raise ValueError('Invalid request size')
            d=json.loads(self.rfile.read(n)); s=scenario(d.get('base',1000),d.get('up',20),d.get('down',20)); a=d.get('answer'); action=d['action']
            if action=='scene': result=scene(s,d.get('step',0))
            elif action=='grade': result=diagnose(s,a); result['probe']=probe(s) if not result['correct'] else None
            elif action=='probe': result={'finding':evaluate_probe(s,d['probe_answer'],diagnose(s,a)['candidates'])}
            elif action=='hint': result={'message':hint(s,int(d['level']),a)}
            elif action=='tutor': result={'message':tutor(s,str(d['question'])[:500],int(d['step']),a)}
            elif action=='variant': result=variant(int(d['seed']))
            else: raise ValueError('Unknown action')
            self.send_response(200)
        except (ValueError,KeyError,TypeError,OverflowError) as e: result={'error':str(e)}; self.send_response(400)
        self.send_header('Content-Type','application/json'); self.end_headers(); self.wfile.write(json.dumps(result).encode())
if __name__=='__main__':
    print('Open http://127.0.0.1:8765'); ThreadingHTTPServer(('127.0.0.1',8765),Handler).serve_forever()
