"""Live, bounded independent-assessment contract probe (local synthetic users only)."""
import asyncio
import re
import secrets
from uuid import UUID, uuid4

from bountyops_schema import validate_identity
from bountyops_student import AUTH, ContractFailure, call, check, client, snapshot, verify_user

ASSESS = '/api/v1/questions/assessment/'
PRIVATE = {'correct_index', 'correct_answer', 'correct_indices', 'answer_key', 'solution', 'explanation', 'hints', 'hidden_tests', 'test_cases'}


def no_keys(value):
    if isinstance(value, dict):
        check(not (PRIVATE & set(value)), 'Private grading field exposed before submission')
        for child in value.values():
            no_keys(child)
    elif isinstance(value, list):
        for child in value:
            no_keys(child)


def catalog_skill(data):
    skills = data.get('skills')
    check(isinstance(skills, list), 'Invalid assessment catalog')
    seen = set()
    for item in skills:
        check(isinstance(item, dict), 'Invalid skill row')
        sid = item.get('skill_id')
        check(isinstance(sid, str) and 1 <= len(sid) <= 150 and sid not in seen, 'Invalid or duplicate skill')
        check(type(item.get('available')) is int and item['available'] > 0, 'Invalid available count')
        seen.add(sid)
    return skills[0]['skill_id'] if skills else None


async def db_state(password, ids, qid=None):
    import asyncpg
    conn = await asyncpg.connect(host='127.0.0.1', port=5432, database='bountycode_test', user='bountyops_test',
        password=password, ssl=False, timeout=5, command_timeout=10, server_settings={'statement_timeout':'10000'})
    try:
        async with conn.transaction(readonly=True, isolation='repeatable_read'):
            validate_identity(await conn.fetchrow('''SELECT current_database() AS db, current_user AS role,
                host(inet_server_addr()) AS host, inet_server_port() AS port,
                current_setting('transaction_read_only') AS readonly'''))
            users = [UUID(i) for i in ids]
            counts = {}
            for table in ('learning_sessions','learning_attempts','learning_evidence','bkt_observations','question_encounters'):
                rows = await conn.fetch(f'SELECT user_id,count(*) AS n FROM public.{table} WHERE user_id=ANY($1::uuid[]) GROUP BY user_id',users)
                counts[table] = [next((r['n'] for r in rows if r['user_id']==u),0) for u in users]
            metadata = None
            if qid is not None:
                row = await conn.fetchrow('''SELECT trust_status,serving_status,is_active,content_version,canonical_skill_id
                    FROM public.question_metadata WHERE question_id=$1''',qid)
                metadata = dict(row) if row else None
            attempts = [dict(r) for r in await conn.fetch('''SELECT id,user_id,question_id,assessment_session_id,passed,score
                    FROM public.learning_attempts WHERE user_id=ANY($1::uuid[])''',users)]
            sessions = [dict(r) for r in await conn.fetch('''SELECT id,user_id,completed,content_version,state,lesson_id
                    FROM public.learning_sessions WHERE user_id=ANY($1::uuid[])''',users)]
            return {'counts':counts,'metadata':metadata,'attempts':attempts,'sessions':sessions}
    finally:
        await conn.close(timeout=5)


def verify_release(meta, version, skill):
    check(meta is not None and meta['trust_status']=='TRUSTED' and meta['serving_status']=='PUBLISHED'
          and meta['is_active'] is True and meta['content_version']==version and meta['canonical_skill_id']==skill,
          'Independent release metadata mismatch')


def verify_durable(before, after, uid, sid, qid, version, result):
    for table, expected in {'learning_sessions':1,'learning_attempts':1,'learning_evidence':1,'bkt_observations':1,'question_encounters':1}.items():
        check(after['counts'][table]==[before['counts'][table][0]+expected,before['counts'][table][1]], 'Durable count/isolation mismatch: '+table)
    rows=after['attempts']; sessions=after['sessions']
    check(len(rows)==1 and len(sessions)==1, 'Unexpected durable rows')
    a=rows[0]; s=sessions[0]
    check(str(a['id'])==str(result.get('attempt_id')) and str(a['user_id'])==uid and str(a['assessment_session_id'])==sid and a['question_id']==qid, 'Attempt identity mismatch')
    correct=result.get('correct')
    check(type(correct) is bool and a['passed'] is correct and a['score']==(10 if correct else 0),'Persisted verdict mismatch')
    check(str(s['id'])==sid and str(s['user_id'])==uid and s['completed'] is True and s['content_version']==version and s['state']=='independent_assessment' and s['lesson_id']=='released-assessment:'+qid,'Session persistence mismatch')


def audit(password, require_owned):
    tag=uuid4().hex
    emails=[f'bountyops-learning-{tag}-{x}@example.com' for x in ('a','b')]
    report={'schema':'bountyops.learning-journey/v1','status':'NOT_VERIFIED','checks':[], 'synthetic_emails':emails,
            'release_authorized':False,'limitations':['One actual released assessment, not exhaustive content verification.',
            'Local legacy authentication; no browser UI, independent correctness oracle, XP or repair completion proof.',
            'No content publication or seeding. Synthetic accounts and attempts remain in local test DB.']}
    current='preflight'
    def record(name,status='PASS',reason=None):
        row={'name':name,'status':status}
        if reason: row['reason']=reason
        report['checks'].append(row)
        print(status+' learning: '+name+((': '+reason) if reason else ''),flush=True)
    def read(qid=None):
        require_owned()
        return asyncio.run(db_state(password,ids,qid))
    try:
        require_owned()
        check(asyncio.run(snapshot(password,emails))=={},'Synthetic identity collision')
        with client() as a, client() as b:
            current='register-and-isolate'
            ids=[]
            for c,email in zip((a,b),emails):
                require_owned()
                data=call(c,'POST',AUTH+'register',200,{'email':email,'password':secrets.token_urlsafe(24)+'Aa9!','name':'BountyOps learning student'})
                uid=str(UUID(data['user']['id']));ids.append(uid)
                verify_user(call(c,'GET',AUTH+'me',200),uid,email)
            check(ids[0]!=ids[1],'Duplicate student identity')
            rows=asyncio.run(snapshot(password,emails))
            check(set(rows)==set(emails) and all(rows[e]['id']==i for e,i in zip(emails,ids)),'Registration persistence mismatch')
            before=read()
            check(all(v==[0,0] for v in before['counts'].values()),'Fresh users already have learning evidence')
            record(current)
            current='assessment-catalog'
            data=call(a,'GET',ASSESS+'catalog',200)
            skill=catalog_skill(data)
            check(call(b,'GET',ASSESS+'catalog',200)==data,'Fresh student catalogs disagree')
            record(current)
            current='missing-assessment-denied'
            call(a,'GET',ASSESS+str(uuid4()),404)
            record(current)
            if skill is None:
                record('released-assessment-roundtrip','BLOCKED','No eligible published independent assessment; no content will be promoted automatically')
                return report
            current='release-and-owner-isolation'
            require_owned()
            started=call(a,'POST',ASSESS+'start',200,{'skill_id':skill})
            sid=str(UUID(started['session_id'])); q=started['question']; qid=q['id']; version=q['version']
            check(isinstance(qid,str) and 1<=len(qid)<=255 and isinstance(version,str) and 1<=len(version)<=100,'Invalid release identity')
            check(started.get('completed') is False and started.get('result') is None and q.get('format')=='single','Invalid initial assessment state')
            no_keys(started)
            verify_release(read(qid)['metadata'],version,skill)
            path=ASSESS+sid
            check(call(a,'GET',path,200)==started,'Owner readback mismatch')
            call(b,'GET',path,404)
            check(call(a,'POST',ASSESS+'start',200,{'skill_id':skill})==started,'Start was not idempotent')
            record(current)
            current='submission-and-durable-evidence'
            options=q.get('options')
            check(isinstance(options,list) and len(options)>=2 and all(isinstance(o,dict) and isinstance(o.get('id'),str) and re.fullmatch(r'[0-9]{1,8}',o['id']) for o in options),'Invalid question options')
            payload={'operation_id':str(uuid4()),'option_id':options[0]['id'],'version':version}
            require_owned()
            call(b,'POST',path+'/answer',404,payload)
            answered=call(a,'POST',path+'/answer',200,payload)
            check(answered.get('session_id')==sid and answered.get('completed') is True and answered['result'].get('status')=='accepted','Assessment not accepted')
            after=read(qid)
            verify_durable(before,after,ids[0],sid,qid,version,answered['result'])
            record(current)
            current='replay-and-conflict'
            check(call(a,'POST',path+'/answer',200,payload)==answered,'Replay result mismatch')
            call(a,'POST',path+'/answer',409,{**payload,'operation_id':str(uuid4())})
            check(call(a,'GET',path,200)==answered,'Completed readback mismatch')
            call(b,'GET',path,404)
            check(read(qid)==after,'Replay or denied access changed durable state')
            record(current)
            require_owned()
            report['status']='PASS'
    except Exception as exc:
        record(current,'FAIL',str(exc) if type(exc) is ContractFailure else type(exc).__name__)
    return report
