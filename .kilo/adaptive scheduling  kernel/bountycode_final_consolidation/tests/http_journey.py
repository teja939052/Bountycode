"""End-to-end HTTP regression on the loopback demo; no private endpoint is exposed.
The test harness uses server-side state ONLY to choose known-correct answers.
Not a test of production authentication or content expertise.
"""
import json,threading,urllib.request,urllib.error,uuid
from demo import make_server
from backend import journey,workshop

def main():
    server=make_server(0);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();base=f'http://127.0.0.1:{server.server_port}'
    requests=0
    def post(path,body,owner='owner-a',expected=200):
        nonlocal requests
        req=urllib.request.Request(base+'/api/journey'+path,data=json.dumps(body).encode(),headers={'Content-Type':'application/json','X-Preview-Test-Owner':owner},method='POST');requests+=1
        try:
            with urllib.request.urlopen(req,timeout=10) as res:
                assert res.status==expected,(path,res.status,expected);return json.load(res)
        except urllib.error.HTTPError as e:
            body=json.load(e);assert e.code==expected,(path,e.code,expected,body);return body
    def command(v,a,value=None,key=None,expected=200,owner='owner-a',revision=None):
        return post('/action',dict(session=v['session'],action=a,value=dict(revision=v['revision'] if revision is None else revision,value=value),idempotency_key=key or uuid.uuid4().hex),owner,expected)
    def child(v,a,value=None):return command(v,'activity',dict(action=a,value=value))
    def state(v):return server.preview_store.sessions[v['session']]['state']
    try:
        catalog=post('/catalog',{});assert len(catalog['topics'])==327
        count=0
        for t in catalog['topics']:
            v=post('/start',{'selection':t['id']});sid=v['session']
            while v['phase']!='review':
                s=state(v);kind,key=s['refs'][s['index']].split(':',1)
                if kind=='m':
                    v=child(v,'challenge');assert 'answer' not in v['activity']['task'];v=child(v,'answer',state(v)['child']['task']['answer'])
                elif kind=='s':
                    v=child(v,'begin');v=child(v,'answer',state(v)['child']['orders'][0].index(0));v=child(v,'answer',state(v)['child']['orders'][1].index(0))
                else:
                    v=child(v,'begin');mapping=state(v)['child']['mapping']
                    for i in range(len(workshop.LESSONS[key]['parts'])):v=child(v,'select',next(k for k,x in mapping.items() if x==i))
                    v=child(v,'submit');v=child(v,'answer',workshop.LESSONS[key]['correct'])
                assert v['activity_done'];v=command(v,'advance');count+=1
            assert len(v['completed'])==len(t['activities'])
            assert post('/view',{'session':sid})['phase']=='review'
        for d in ['all',*catalog['domains']]:
            v=post('/start',{'selection':'assessment:'+d});command(v,'hint',expected=400)
            while v['phase']=='assessment':
                assert 'answer' not in v['question'];s=state(v);v=command(v,'answer',s['questions'][len(s['responses'])]['answer'])
            assert v['score']==v['total']
        # Project and interview workflows, owner scope, replay and stale state.
        for p in catalog['projects']:
            v=post('/start',{'selection':'project:'+p['id']});command(v,'finish',expected=400)
            for i in range(len(v['checks'])):v=command(v,'toggle',i)
            v=command(v,'finish');assert v['phase']=='review'
        for i in catalog['interviews']:
            v=post('/start',{'selection':'interview:'+i['id']});v=command(v,'respond','I will explain the constraints, reasoning and test evidence.');v=command(v,'respond','I will compare alternatives and verify the boundary conditions.');assert v['phase']=='rubric';v=command(v,'finish');assert v['self_assessed']
        v=post('/start',{'selection':catalog['topics'][0]['id']});post('/view',{'session':v['session']},'owner-b',404)
        command(v,'activity',{'action':'begin'},owner='owner-b',expected=404);one=command(v,'activity',{'action':'begin'},key='replay');again=command(v,'activity',{'action':'begin'},key='replay');assert one==again
        command(v,'activity',{'action':'begin'},expected=409);command(v,'activity',{'action':'hint'},key='replay',expected=409)
        print(f'PASS: {requests} HTTP requests; 327 topics, {count} activity visits, 17 assessment selections, 7 project and 8 interview flows; owner/replay/revision checks')
    finally:server.shutdown();server.server_close();thread.join()
if __name__=='__main__':main()
