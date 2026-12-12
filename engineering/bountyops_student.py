"""Bounded real HTTP legacy-auth probe, called only inside an owned session."""
import asyncio
import json
import secrets
from uuid import UUID, uuid4

from bountyops_schema import validate_identity

BASE = 'http://127.0.0.1:4173'
AUTH = '/api/v1/auth/'
ADMIN = '/api/v1/analytics/admin/overview'


class ContractFailure(Exception):
    pass


def check(condition, reason):
    if not condition:
        raise ContractFailure(reason)


def client():
    import httpx
    return httpx.Client(base_url=BASE, timeout=15, trust_env=False, follow_redirects=False,
                        headers={'Origin':BASE, 'Accept':'application/json'})


def call(c, method, path, status, payload=None):
    # All call sites use fixed local paths. Do not record bodies or credentials.
    check(path.startswith('/api/v1/') and not path.startswith('//'), 'Unexpected request path')
    kwargs = {} if payload is None else {'json':payload}
    r = c.request(method, path, **kwargs)

    if r.status_code == 429 and status != 429:
        reason = "unknown throttling mechanism"

        if len(r.content) <= 8192:
            try:
                detail = r.json().get("detail")
                if detail == "Duplicate request":
                    reason = "duplicate-request guard"
                elif r.headers.get("Retry-After"):
                    reason = "rate limiter or temporary throttling"
            except (ValueError, AttributeError):
                pass

        raise ContractFailure(
            f"{method} {path}: received 429 ({reason})"
        )

    check(r.status_code == status, f'{method} {path}: expected {status}, received {r.status_code}')
    check(len(r.content) <= 1024*1024, 'Response too large')
    if status == 200:
        data = r.json()
        check(isinstance(data, dict), 'Expected JSON object')
        return data
    return None


async def snapshot(password, emails):
    import asyncpg
    conn = await asyncpg.connect(host='127.0.0.1', port=5432, database='bountycode_test',
                                 user='bountyops_test', password=password, ssl=False,
                                 timeout=5, command_timeout=10,
                                 server_settings={'statement_timeout':'10000'})
    try:
        async with conn.transaction(readonly=True, isolation='repeatable_read'):
            validate_identity(await conn.fetchrow('''SELECT current_database() AS db, current_user AS role,
                host(inet_server_addr()) AS host, inet_server_port() AS port,
                current_setting('transaction_read_only') AS readonly'''))
            rows = await conn.fetch('''SELECT id, email, plan, onboarding, refresh_jti IS NOT NULL AS refresh_active
                FROM public.users WHERE email=ANY($1::text[])''', list(emails))
            result = {}
            for r in rows:
                onboarding = r['onboarding']
                if isinstance(onboarding, str):
                    onboarding = json.loads(onboarding)
                result[r['email']] = {'id':str(r['id']), 'plan':r['plan'], 'onboarding':onboarding,
                                       'refresh_active':r['refresh_active']}
            return result
    finally:
        await conn.close(timeout=5)


def verify_user(data, uid, email):
    check(data.get('id') == uid and data.get('email') == email, 'Account identity mismatch')
    check(data.get('plan') == 'free' and data.get('is_admin') is False, 'Unexpected student privileges')


def audit(password, require_owned):
    tag = uuid4().hex
    emails = [f'bountyops-{tag}-{suffix}@example.com' for suffix in ('a','b')]
    creds = [{'email':e, 'password':secrets.token_urlsafe(24)+'Aa9!'} for e in emails]
    report = {'schema':'bountyops.student-journey/v1', 'status':'NOT_VERIFIED', 'checks':[],
              'synthetic_emails':emails, 'release_authorized':False,
              'limitations':['Local legacy auth API via frontend proxy only, not Supabase or authenticated browser UI.',
                             'Synthetic test accounts and related audit/email records may remain; no deletion.',
                             'Logout tests cookie clearing and refresh revocation, not stolen access-token revocation.',
                             'No learning, assessment, billing or arbitrary object-ID authorization coverage.']}
    current = 'preflight'
    def passed(name):
        report['checks'].append({'name':name,'status':'PASS'})
        print('PASS student:',name,flush=True)
    def read():
        require_owned()
        return asyncio.run(snapshot(password, emails))
    try:
        require_owned()
        check(read() == {}, 'Synthetic account collision')
        with client() as a, client() as b, client() as replay:
            current = 'register-two-students'
            ids = []
            for c, cred in zip((a,b),creds):
                data = call(c,'POST',AUTH+'register',200,{**cred,'name':'BountyOps synthetic student'})
                uid = str(UUID(data['user']['id']))
                check(data['user']['email'] == cred['email'], 'Registration email mismatch')
                check(bool(c.cookies.get('pp_token')) and bool(c.cookies.get('pp_refresh_token')), 'Missing session cookies')
                ids.append(uid)
            check(ids[0]!=ids[1], 'Duplicate student identity')
            rows = read()
            check(set(rows)==set(emails) and all(rows[e]['id']==i and rows[e]['plan']=='free' for e,i in zip(emails,ids)), 'Registration not persisted')
            passed(current)
            current = 'login-and-identity-isolation'
            a.cookies.clear(); b.cookies.clear()
            call(a,'POST',AUTH+'login',401,{**creds[0],'password':'incorrect-password-9!'})
            for c, cred, uid in zip((a,b),creds,ids):
                call(c,'POST',AUTH+'login',200,cred)
                verify_user(call(c,'GET',AUTH+'me',200),uid,cred['email'])
            passed(current)
            current = 'student-admin-denied'
            for c in (a,b):
                call(c,'GET',ADMIN,403)
            passed(current)
            current = 'onboarding-persistence-and-isolation'
            check(call(b,'GET',AUTH+'onboarding-status',200).get('completed') is False, 'Student B already onboarded')
            payload={'klass':'2','target_companies':['TCS'],'career_goals':['Software engineering'],'tech_interests':['Python']}
            call(a,'POST',AUTH+'onboarding-complete',200,payload)
            status=call(a,'GET',AUTH+'onboarding-status',200)
            check(status.get('completed') is True and status.get('class')==payload['klass'] and status.get('tech_interests')==payload['tech_interests'], 'Onboarding readback mismatch')
            check(call(b,'GET',AUTH+'onboarding-status',200).get('completed') is False, 'Student B onboarding changed')
            rows=read()
            check(rows[emails[0]]['onboarding'].get('completed') is True and rows[emails[0]]['onboarding'].get('target_companies')==payload['target_companies'] and not (rows[emails[1]]['onboarding'] or {}).get('completed'), 'Independent onboarding persistence/isolation mismatch')
            passed(current)
            current = 'refresh-rotation'
            old=a.cookies.get('pp_refresh_token')
            call(a,'POST',AUTH+'refresh',200)
            new=a.cookies.get('pp_refresh_token')
            check(bool(old) and bool(new) and old!=new,'Refresh cookie did not rotate')
            replay.cookies.set('pp_refresh_token',old)
            call(replay,'POST',AUTH+'refresh',401)
            verify_user(call(a,'GET',AUTH+'me',200),ids[0],emails[0])
            passed(current)
            current = 'logout-refresh-revocation'
            for c in (a,b):
                old=c.cookies.get('pp_refresh_token')
                check(bool(old),'Missing refresh cookie before logout')
                call(c,'POST',AUTH+'logout',200)
                check(not c.cookies.get('pp_token') and not c.cookies.get('pp_refresh_token'),'Logout did not clear cookies')
                call(c,'GET',AUTH+'me',401)
                replay.cookies.clear(); replay.cookies.set('pp_refresh_token',old)
                call(replay,'POST',AUTH+'refresh',401)
            rows=read()
            check(all(rows[e]['refresh_active'] is False for e in emails),'Refresh state not revoked in PostgreSQL')
            passed(current)
        require_owned()
        report['status']='PASS'
    except Exception as exc:
        report['checks'].append({'name':current,'status':'FAIL','reason':str(exc) if type(exc) is ContractFailure else type(exc).__name__})
        print('FAIL student:',current,report['checks'][-1]['reason'],flush=True)
    return report
