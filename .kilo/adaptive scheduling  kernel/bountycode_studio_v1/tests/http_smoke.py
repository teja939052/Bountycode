import json,urllib.request,subprocess,sys,time
from pathlib import Path
root=Path(__file__).resolve().parents[1]
p=subprocess.Popen([sys.executable,'demo.py'],cwd=root,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
 def post(path,data):
  req=urllib.request.Request('http://127.0.0.1:8766'+path,json.dumps(data).encode(),{'Content-Type':'application/json'})
  with urllib.request.urlopen(req,timeout=2) as r:return json.load(r)
 for i in range(20):
  try:
   with urllib.request.urlopen('http://127.0.0.1:8766/',timeout=1) as r:assert r.status==200
   break
  except OSError:time.sleep(.1)
 for family,action,value in [('stack','add',77),('queue','add',77),('binary','step',None),('insertion','step',None),('bfs','step',None),('percentage','step',None)]:
  s=post('/api/start',{'family':family});s=post('/api/action',{'session':s['session'],'action':action,'value':value});assert s['scene']['tick']==1
  s=post('/api/action',{'session':s['session'],'action':'challenge'});assert s['scene'] is None and 'answer' not in s['task'];s=post('/api/action',{'session':s['session'],'action':'hint'});assert s['hints']==1
 print('HTTP smoke passed for all six families.')
finally:p.terminate();p.wait(timeout=5)
