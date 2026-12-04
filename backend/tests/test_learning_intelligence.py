import unittest
from datetime import datetime,timezone
from app.services.learning_studio.intelligence_policy import *
class Policy(unittest.TestCase):
 def test_bkt(self): self.assertGreater(bkt(.1,True),bkt(.1,False))
 def test_bad_bkt(self):
  with self.assertRaises(ValueError):bkt(float('nan'),True)
 def test_graph(self):self.assertEqual(topo({'b':['a'],'a':[]}),['a','b'])
 def test_cycle(self):
  with self.assertRaises(ValueError):topo({'a':['b'],'b':['a']})
 def test_unknown(self):
  with self.assertRaises(ValueError):topo({'a':['b']})
 def test_readiness(self):self.assertIsNone(readiness({'mastery':1})['score'])
 def test_full(self):self.assertEqual(readiness(dict.fromkeys(['mastery','assessment','transfer','retention','consistency'],1))['score'],100)
 def test_mastery(self):self.assertEqual(mastery(20,20,18,20,5,3),5)
 def test_no_retention(self):self.assertEqual(mastery(20,20,18,20,5,0),4)
 def test_no_independent(self):self.assertEqual(mastery(20,0,0,0,0,0),2)
 def test_review(self):self.assertEqual(review(365,5,True,datetime.now(timezone.utc))['days'],365)
 def test_failed_review(self):self.assertEqual(review(30,2,False,datetime.now(timezone.utc))['days'],1)
 def test_priority(self):self.assertEqual(prioritize([dict(id='a',eligible=True,urgency=0,learning_need=0,goal=0,repair=True),dict(id='b',eligible=False)]),['a'])
 def test_company(self):self.assertIsNone(company_coverage({'c':{'s':1}}, {})['c']['coverage'])
 def test_hint(self):self.assertIsNone(hint_at(['x'],1))
 def test_diagnosis(self):self.assertEqual(diagnosis([{'id':'a','conditions':{'q':1}},{'id':'b','conditions':{'q':1}}],{'q':1})['status'],'ambiguous')
 def test_retest(self):
  q=dict(id='q',family='f',skill_id='s',trust_status='TRUSTED',publication_status='PUBLISHED')
  self.assertEqual(retests([q],set(),{'f'},'s'),[]);self.assertEqual(retests([q],set(),set(),'s'),['q'])
