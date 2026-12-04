"""Run from package root: python -m tests.http_smoke (or PYTHONPATH=. python tests/http_smoke.py)."""
import subprocess,sys,time,json,urllib.request
from backend.engine import FAMILIES
from backend.domains import META
from uuid import uuid4
p=subprocess.Popen([sys.executable,'demo.py'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
base='http://127.0.0.1:8769'
def post(path,body):
    req=urllib.request.Request(base+path,json.dumps(body).encode(),{'Content-Type':'application/json'});return json.load(urllib.request.urlopen(req,timeout=5))
def act(s,action,value=None):return post('/api/action',dict(session=s['session'],action=action,value=value,idempotency_key=uuid4().hex))
try:
    for _ in range(50):
        try:urllib.request.urlopen(base,timeout=.2).close();break
        except OSError:time.sleep(.1)
    else:raise RuntimeError('Server did not start')
    for f in FAMILIES:
        s=post('/api/start',{'family':f});assert s['scene']['family']==f
        if f in META:
            s=act(s,'inputs',s['scene']['inputs']);s=act(s,'step');assert s['scene']['tick']==1
        s=act(s,'challenge');assert 'answer' not in s['task'];assert s['phase']=='challenge'
    s=post('/api/start',{'family':'ratio'});s=act(s,'challenge');s=act(s,'answer',-1);s=act(s,'answer',-1);assert s['phase']=='repair_lab'
    while not s['scene']['done']:s=act(s,'step')
    s=act(s,'retest');assert s['phase']=='challenge';s=act(s,'explore');s=act(s,'mock_start')
    for _ in range(6):s=act(s,'mock_answer',0)
    assert s['mock']['done'] and len(s['mock']['review'])==6
    print(f'HTTP smoke passed: {len(FAMILIES)} families, repair/retest and mixed mock')
finally:p.terminate();p.wait(timeout=5)
