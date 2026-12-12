import unittest
from unittest.mock import Mock, patch
from uuid import uuid4
import bountyops_student as s


class Response:
    def __init__(self, status, body=None):
        self.status_code=status; self.body=body; self.content=b'{}'
    def json(self): return self.body


class Cookies(dict):
    def set(self, name, value): self[name]=value


class FakeClient:
    def __init__(self, server): self.server=server; self.cookies=Cookies()
    def __enter__(self): return self
    def __exit__(self,*args): pass
    def request(self, method, path, **kwargs):
        db=self.server; action=path.split('/')[-1]; data=kwargs.get('json',{})
        def issue(email):
            token=uuid4().hex; refresh=uuid4().hex
            db.tokens[token]=email; db.rows[email]['refresh']=refresh
            self.cookies.update(pp_token=token,pp_refresh_token=refresh)
        email=db.tokens.get(self.cookies.get('pp_token'))
        if action=='register':
            email=data['email']; db.rows[email]={'id':str(uuid4()),'plan':'free','onboarding':{},'password':data['password']};issue(email)
            return Response(200,{'user':{'id':db.rows[email]['id'],'email':email}})
        if action=='login':
            email=data['email']
            if db.rows[email]['password']!=data['password']:return Response(401)
            issue(email);return Response(200,{})
        if action=='refresh':
            old=self.cookies.get('pp_refresh_token')
            email=next((e for e,r in db.rows.items() if old and r.get('refresh')==old),None)
            if email is None:return Response(401)
            issue(email);return Response(200,{})
        if not email:return Response(401)
        row=db.rows[email]
        if action=='me':return Response(200,{'id':row['id'],'email':email,'plan':'free','is_admin':False})
        if action=='overview':return Response(db.admin_status)
        if action=='onboarding-complete':
            if db.persist:row['onboarding']={'completed':True,'class':data['klass'],'tech_interests':data['tech_interests'],'target_companies':data['target_companies']}
            return Response(200,{})
        if action=='onboarding-status':return Response(200,{'completed':False,**row['onboarding']})
        if action=='logout':row['refresh']=None;self.cookies.clear();return Response(200,{})
        raise AssertionError(action)


class FakeServer:
    def __init__(self, admin_status=403, persist=True, lie=False):
        self.rows={};self.tokens={};self.admin_status=admin_status;self.persist=persist;self.lie=lie
    async def snapshot(self,password,emails):
        result={e:{'id':r['id'],'plan':r['plan'],'onboarding':r['onboarding'] if not self.lie else {},'refresh_active':bool(r.get('refresh'))} for e,r in self.rows.items() if e in emails}
        return result


class StudentTests(unittest.TestCase):
    def exercise(self, **kwargs):
        server=FakeServer(**kwargs)
        with patch.object(s,'client',side_effect=lambda:FakeClient(server)),patch.object(s,'snapshot',side_effect=server.snapshot):
            result=s.audit('private-password',Mock())
        self.assertNotIn('private-password',str(result));self.assertNotIn('pp_token',str(result));return result
    def test_full_journey(self):
        r=self.exercise();self.assertEqual(r['status'],'PASS');self.assertEqual(len(r['checks']),6)
    def test_admin_leak_fails(self):
        r=self.exercise(admin_status=200);self.assertEqual(r['status'],'NOT_VERIFIED');self.assertEqual(r['checks'][-1]['name'],'student-admin-denied')
    def test_no_persistence_fails(self):
        r=self.exercise(persist=False);self.assertEqual(r['status'],'NOT_VERIFIED');self.assertEqual(r['checks'][-1]['name'],'onboarding-persistence-and-isolation')
    def test_database_disagrees_fails(self):
        r=self.exercise(lie=True);self.assertEqual(r['status'],'NOT_VERIFIED');self.assertIn('Independent onboarding',r['checks'][-1]['reason'])
    def test_ownership_failure_blocks_writes(self):
        with patch.object(s,'client') as c:
            r=s.audit('private-password',Mock(side_effect=ValueError('secret')))
        c.assert_not_called();self.assertEqual(r['status'],'NOT_VERIFIED');self.assertNotIn('secret',str(r))
    def test_no_redirect_or_env_proxy(self):
        import sys
        m=Mock()
        with patch.dict(sys.modules,{'httpx':m}):s.client()
        self.assertEqual(m.Client.call_args.kwargs['base_url'],s.BASE);self.assertFalse(m.Client.call_args.kwargs['trust_env']);self.assertFalse(m.Client.call_args.kwargs['follow_redirects'])
    def test_bad_path(self):
        c=Mock()
        with self.assertRaises(s.ContractFailure):s.call(c,'GET','https://example.com',200)
        c.request.assert_not_called()
