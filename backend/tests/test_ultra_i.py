import unittest,tempfile, pathlib
from app.services.learning_studio.transfer_i import generate,FAMILIES
from app.services.learning_studio.practice_i import PreviewPractice,PracticeError
from app.services.learning_studio.adaptive_i import coaching_summary,offer_repair,tutor_context
from types import SimpleNamespace
class Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.p=PreviewPractice(pathlib.Path(self.tmp.name)/'local.db')
 def test_families(self):
  for f in FAMILIES:
   for seed in range(100):
    t=generate(f,seed); self.assertEqual(t,generate(f,seed)); self.assertIs(type(t.answer),int); self.assertEqual(len(t.hints),2); self.assertNotIn('answer',t.public())
 def test_bounds(self):
  import ast,re
  for seed in range(100):
   t=generate('lower_bound',seed); a=ast.literal_eval(re.search(r'\[.*?\]',t.prompt)[0]); target=int(re.search(r'>= (\d+)',t.prompt)[1]); self.assertEqual(t.answer,next((i for i,v in enumerate(a) if v>=target),len(a)))
 def test_join(self):
  import ast,re
  for seed in range(100):
   t=generate('join_count',seed); a,b=map(ast.literal_eval,re.findall(r'\[.*?\]',t.prompt)); rows=[(x,y) for x in a for y in ([v for v in b if v==x] or [None])]; self.assertEqual(t.answer,len(rows))
 def test_owner(self):
  s=self.p.start('a','lower_bound'); self.assertRaises(PracticeError,self.p.act,'b',s['id'],'request01','hint')
 def test_retry(self):
  s=self.p.start('a','range_sum'); args=('a',s['id'],'request01','hint'); self.assertEqual(self.p.act(*args),self.p.act(*args)); self.assertRaises(PracticeError,self.p.act,'a',s['id'],'request01','submit',1)
 def test_persist(self):
  s=self.p.start('a','range_sum'); self.p.act('a',s['id'],'request01','hint'); q=PreviewPractice(self.p.path); out=q.act('a',s['id'],'request02','submit',0); self.assertFalse(out['independent']); self.assertEqual(len(q.history('a')),1); self.assertEqual(q.history('b'),[]); self.assertRaises(PracticeError,q.act,'a',s['id'],'request03','submit',0)
 def test_summary(self):
  o={'stage':0,'attempt':1,'hints':0,'correct':False,'candidate_signal':'x'}; s=SimpleNamespace(id='1',user_id='a',mission_id='g.dsa.012',observations=[o]); t=SimpleNamespace(id='2',user_id='a',mission_id=s.mission_id,observations=[o]); v=coaching_summary([s,s,t],'a'); self.assertEqual(v['stages'][0]['wrong'],2); self.assertEqual(v['repeated_candidates'][0]['distinct_sessions'],2); self.assertEqual(offer_repair(v,s.mission_id)['family'],'lower_bound'); self.assertEqual(coaching_summary([s],'b')['stages'],[]); self.assertNotIn('answer',tutor_context({'answer':1,'mission_id':s.mission_id},v)['lesson'])
 def test_independent(self):
  s=self.p.start('a','work_rate'); out=self.p.act('a',s['id'],'request01','submit',0); self.assertTrue(out['independent']); self.assertFalse(out['correct'])
if __name__=='__main__': unittest.main()
