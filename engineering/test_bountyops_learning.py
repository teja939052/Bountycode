import unittest
from unittest.mock import Mock, AsyncMock, patch
from uuid import uuid4
import bountyops_learning as l


class LearningTests(unittest.TestCase):
    def test_catalog_empty(self):
        self.assertIsNone(l.catalog_skill({'skills':[]}))
    def test_catalog_nonempty(self):
        self.assertEqual(l.catalog_skill({'skills':[{'skill_id':'coding.variables','available':1}]}),'coding.variables')
    def test_invalid_catalog(self):
        for data in ({}, {'skills':[{'skill_id':'x','available':True}]}, {'skills':[{'skill_id':'x','available':0}]}, {'skills':[{'skill_id':'x','available':1}]*2}):
            with self.subTest(data=data), self.assertRaises(l.ContractFailure): l.catalog_skill(data)
    def test_private_grading_fields(self):
        l.no_keys({'question':{'options':[{'id':'0','text':'value'}]}})
        with self.assertRaises(l.ContractFailure): l.no_keys({'question':{'nested':[{'correct_index':0}]}})
    def test_release_metadata(self):
        meta=dict(trust_status='TRUSTED',serving_status='PUBLISHED',is_active=True,content_version='v1',canonical_skill_id='coding.variables')
        l.verify_release(meta,'v1','coding.variables')
        for key,val in [('trust_status','UNVERIFIED'),('serving_status','UNPUBLISHED'),('is_active',False),('content_version','v2'),('canonical_skill_id','x')]:
            with self.subTest(key=key), self.assertRaises(l.ContractFailure):l.verify_release({**meta,key:val},'v1','coding.variables')
    def test_durable_evidence(self):
        uid,sid,aid=map(str,(uuid4(),uuid4(),uuid4()))
        tables=('learning_sessions','learning_attempts','learning_evidence','bkt_observations','question_encounters')
        before={'counts':{t:[0,0] for t in tables}}
        after={'counts':{t:[1,0] for t in tables},'attempts':[dict(id=aid,user_id=uid,assessment_session_id=sid,question_id='q',passed=True,score=10)],'sessions':[dict(id=sid,user_id=uid,completed=True,content_version='v1',state='independent_assessment',lesson_id='released-assessment:q')]}
        verdict={'attempt_id':aid,'correct':True}
        l.verify_durable(before,after,uid,sid,'q','v1',verdict)
        after['counts']['learning_evidence']=[2,0]
        with self.assertRaises(l.ContractFailure):l.verify_durable(before,after,uid,sid,'q','v1',verdict)
        after['counts']['learning_evidence']=[1,0];after['counts']['learning_attempts']=[1,1]
        with self.assertRaises(l.ContractFailure):l.verify_durable(before,after,uid,sid,'q','v1',verdict)
    def test_owner_preflight(self):
        with patch.object(l,'client') as c:
            r=l.audit('secret',Mock(side_effect=ValueError('secret')))
        c.assert_not_called();self.assertEqual(r['status'],'NOT_VERIFIED');self.assertNotIn('secret',str(r))
    def test_empty_catalog_blocks_roundtrip(self):
        users={}
        def call(c,method,path,status,payload=None):
            if path==l.AUTH+'register':
                user={'id':str(uuid4()),'email':payload['email'],'plan':'free','is_admin':False};users[c]=user;return {'user':user}
            if path==l.AUTH+'me':return users[c]
            if path==l.ASSESS+'catalog':return {'skills':[]}
            self.assertEqual(status,404)
        async def snapshot(password,emails):return {u['email']:u for u in users.values()}
        async def db_state(*a):return {'counts':{'learning_sessions':[0,0]}}
        from unittest.mock import MagicMock
        with patch.object(l,'client',side_effect=[MagicMock(),MagicMock()]),patch.object(l,'call',side_effect=call),patch.object(l,'snapshot',side_effect=snapshot),patch.object(l,'db_state',side_effect=db_state):
            r=l.audit('secret',Mock())
        self.assertEqual(r['status'],'NOT_VERIFIED');self.assertEqual(r['checks'][-1]['status'],'BLOCKED')

    def test_full_live_contract_model(self):
        from unittest.mock import MagicMock
        users={}; ids=[]; sid=str(uuid4()); aid=str(uuid4()); qid='fixture-question'; version='v1'; skill='coding.variables'
        state={'completed':False,'started':False,'payload':None}
        initial={'session_id':sid,'completed':False,'result':None,'question':{'id':qid,'version':version,'format':'single','options':[{'id':'0','text':'a'},{'id':'1','text':'b'}]}}
        result={'attempt_id':aid,'status':'accepted','correct':True}
        answered={'session_id':sid,'completed':True,'result':result}
        def call(c,method,path,status,payload=None):
            if path==l.AUTH+'register':
                user={'id':str(uuid4()),'email':payload['email'],'plan':'free','is_admin':False};users[c]=user;ids.append(user['id']);return {'user':user}
            if path==l.AUTH+'me':return users[c]
            if path==l.ASSESS+'catalog':return {'skills':[{'skill_id':skill,'available':1}]}
            if path==l.ASSESS+'start':state['started']=True;return initial
            if users[c]['id']!=ids[0] or not path.startswith(l.ASSESS+sid):
                self.assertEqual(status,404);return None
            if method=='GET':return answered if state['completed'] else initial
            if state['completed'] and payload!=state['payload']:
                self.assertEqual(status,409);return None
            state.update(completed=True,payload=payload);return answered
        async def snapshot(password,emails):return {u['email']:u for u in users.values()}
        async def db_state(*args):
            counts={t:[int(state['completed']),0] for t in ('learning_attempts','learning_evidence','bkt_observations')}
            counts.update(learning_sessions=[int(state['started']),0],question_encounters=[int(state['started']),0])
            return {'counts':counts,'metadata':dict(trust_status='TRUSTED',serving_status='PUBLISHED',is_active=True,content_version=version,canonical_skill_id=skill),
                'attempts':[dict(id=aid,user_id=ids[0],assessment_session_id=sid,question_id=qid,passed=True,score=10)] if state['completed'] else [],
                'sessions':[dict(id=sid,user_id=ids[0],completed=state['completed'],content_version=version,state='independent_assessment',lesson_id='released-assessment:'+qid)] if state['started'] else []}
        with patch.object(l,'client',side_effect=[MagicMock(),MagicMock()]),patch.object(l,'call',side_effect=call),patch.object(l,'snapshot',side_effect=snapshot),patch.object(l,'db_state',side_effect=db_state):
            report=l.audit('private',Mock())
        self.assertEqual(report['status'],'PASS');self.assertEqual(len(report['checks']),6)
        self.assertNotIn('private',str(report));self.assertNotIn(qid,str(report))
