"""Small fixed local HTTP load baseline. Never a production capacity certificate."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import http.client
import json
import math
import secrets
import time
from uuid import UUID, uuid4

from bountyops_runtime import MAX_BODY, check_response
from bountyops_student import AUTH, call, client, check

HEALTH_STAGES = ((1, 16), (4, 16), (8, 16), (16, 16))
AUTH_STAGES = ((4, 16), (8, 16))


def percentile(values, fraction):
    if not values:
        return None
    return round(sorted(values)[max(0, math.ceil(len(values)*fraction)-1)], 2)


def request(kind, account=None):
    start = time.monotonic()
    status = None
    valid = False
    reason = 'response-contract'
    conn = http.client.HTTPConnection('127.0.0.1', 8000, timeout=10)
    try:
        headers = {'Accept':'application/json', 'Connection':'close'}
        if kind == 'health' and account is None:
            path = '/health'
        elif kind == 'identity' and account is not None:
            path = AUTH+'me'
            headers['Authorization'] = 'Bearer '+account['token']
        else:
            raise ValueError('Unsupported load contract')
        conn.request('GET', path, headers=headers)
        response = conn.getresponse()
        status = response.status
        body = response.read(MAX_BODY+1)
        if len(body) > MAX_BODY:
            reason = 'response-too-large'
        elif kind == 'health':
            valid = check_response('health',status,response.getheader('Content-Type',''),body)
        elif status == 200 and 'application/json' in response.getheader('Content-Type','').lower():
            data = json.loads(body)
            valid = (isinstance(data,dict) and data.get('id') == account['id']
                     and data.get('email') == account['email'] and data.get('plan') == 'free'
                     and data.get('is_admin') is False)
    except Exception as exc:
        reason = type(exc).__name__
    finally:
        conn.close()
    return {'status':status, 'pass':valid, 'reason':None if valid else reason,
            'ms':(time.monotonic()-start)*1000}


def stage(kind, workers, count, accounts=()):
    allowed = HEALTH_STAGES if kind == 'health' else AUTH_STAGES if kind == 'identity' else ()
    if (workers,count) not in allowed or (kind == 'identity' and len(accounts)!=2) or (kind=='health' and accounts):
        raise ValueError('Only fixed bounded local workload supported')
    start = time.monotonic()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        rows = list(pool.map(lambda i: request(kind, accounts[i%2] if accounts else None),range(count)))
    elapsed = time.monotonic()-start
    latencies = [r['ms'] for r in rows]
    passed = sum(r['pass'] is True for r in rows)
    return {'kind':kind,'workers':workers,'requested':count,'completed':len(rows),'passed':passed,
            'status':'PASS' if passed==count and len(rows)==count else 'NOT_VERIFIED',
            'http_statuses':dict(Counter(str(r['status']) for r in rows)),
            'failure_reasons':dict(Counter(r['reason'] for r in rows if not r['pass'])),
            'elapsed_seconds':round(elapsed,3),'requests_per_second':round(count/max(elapsed,1e-9),2),
            'p50_ms':percentile(latencies,.5),'p95_ms':percentile(latencies,.95),'max_ms':percentile(latencies,1)}


def register_accounts(require_owned):
    tag = uuid4().hex
    accounts = []
    for suffix in ('a','b'):
        require_owned()
        email = f'bountyops-load-{tag}-{suffix}@example.com'
        with client() as c:
            data = call(c,'POST',AUTH+'register',200,{'email':email,'name':'BountyOps load fixture','password':secrets.token_urlsafe(24)+'Aa9!'})
        check(data['user']['email']==email and isinstance(data['token'],str) and bool(data['token']), 'Registration contract failed')
        accounts.append({'id':str(UUID(data['user']['id'])),'email':email,'token':data['token']})
    check(accounts[0]['id']!=accounts[1]['id'],'Duplicate fixture identity')
    return accounts


def audit(require_owned):
    report = {'schema':'bountyops.load/v1','status':'NOT_VERIFIED','stages':[], 'issues':[],
              'release_authorized':False,'limitations':[
                  'Fixed local closed-loop baseline, maximum 16 workers; not a sustained traffic or production capacity test.',
                  'Health requests are exempt from the pinned IP limiter; authenticated phase uses 32 GETs and two registrations.',
                  'Direct backend HTTP only, no compiler, payments, external providers or learning workload.',
                  'No latency SLO certified; timing includes new TCP connection and response read.',
                  'Synthetic legacy-auth accounts and related records may remain; no deletion.',
                  'Clean session environment is not an OS sandbox.']}
    def run(kind, schedule, accounts=()):
        for workers,count in schedule:
            require_owned()
            row = stage(kind,workers,count,accounts)
            require_owned()
            report['stages'].append(row)
            print(f"{row['status']} load: {kind} workers={workers} {row['passed']}/{count} p95={row['p95_ms']}ms rps={row['requests_per_second']}",flush=True)
            if row['status']!='PASS':
                return False
        return True
    try:
        if not run('health',HEALTH_STAGES):
            report['issues'].append('Health load contract failed; stopped before identity load')
            return report
        accounts = register_accounts(require_owned)
        if not run('identity',AUTH_STAGES,accounts):
            report['issues'].append('Identity load contract failed')
            return report
        require_owned()
        report['status']='PASS'
    except Exception as exc:
        report['issues'].append(type(exc).__name__)
    return report
