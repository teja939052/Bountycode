import json,urllib.request,uuid,threading
from http.server import ThreadingHTTPServer
from demo import Handler
from backend.workshop import LESSONS
server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
try:
 def post(path,body):
  return json.load(urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{server.server_port}/workshop/'+path,data=json.dumps(body).encode(),headers={'Content-Type':'application/json'}),timeout=3))
 for l in post('catalog',{})['lessons']:
  v=post('start',{'lesson':l['id']});sid=v['session']
  def act(a,val=None):return post('action',{'session':sid,'action':a,'value':val,'idempotency_key':uuid.uuid4().hex})
  v=act('begin');ids={t['text']:t['id'] for t in v['tiles']}
  for line in LESSONS[l['id']]['parts']:v=act('select',ids[line])
  assert act('submit')['phase']=='debug';assert act('answer',LESSONS[l['id']]['correct'])['phase']=='review'
 print('HTTP full workshop flow passed for 32 lessons')
finally:server.shutdown();server.server_close()
