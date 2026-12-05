import unittest
from types import SimpleNamespace
from datetime import datetime, timezone, timedelta
from app.services.learning_studio.adaptive_k import summarize,guidance,tutor_context
NOW=datetime(2026,12,5,tzinfo=timezone.utc)
class Catalog:
 def view(self,s,u):
  if s.id=='stale': raise ValueError('stale')
  return {}
def session(i,correct=False,hints=0,owner='u',preview=False,signal='boundary'):
 return SimpleNamespace(id=i,user_id=owner,preview=preview,mission_id='g.dsa.012',observations=[dict(stage=0,correct=correct,attempt=1,hints=hints,candidate_signal=None if correct else signal)])
def summary(*s): return summarize([(x,NOW-timedelta(minutes=len(s)-i)) for i,x in enumerate(s)],Catalog(),'u',NOW)
class Tests(unittest.TestCase):
 def test_empty(self): self.assertEqual(guidance(summary(),'g.dsa.012')['mode'],'discover')
 def test_repeat(self): self.assertEqual(guidance(summary(session('a'),session('b')),'g.dsa.012')['mode'],'repair')
 def test_duplicate(self): self.assertEqual(summary(session('a'),session('a'))['stages'][0]['sessions'],1)
 def test_foreign_preview_stale(self): self.assertFalse(summary(session('a',owner='v'),session('b',preview=True),session('stale'))['stages'])
 def test_old_future(self): self.assertFalse(summarize([(session('a'),NOW-timedelta(days=31)),(session('b'),NOW+timedelta(days=1))],Catalog(),'u',NOW)['stages'])
 def test_recovery(self): self.assertEqual(guidance(summary(session('a'),session('b'),session('c',True),session('d',True)),'g.dsa.012')['mode'],'transfer')
 def test_assisted(self): self.assertEqual(guidance(summary(session('a',True,1)),'g.dsa.012')['mode'],'scaffold')
 def test_single_wrong(self): self.assertEqual(guidance(summary(session('a')),'g.dsa.012')['mode'],'scaffold')
 def test_context(self):
  c=tutor_context({'mission_id':'g.dsa.012','title':'Search','answer':'SECRET','feedback':'SECRET'},summary(session('a'))); self.assertNotIn('SECRET',str(c)); self.assertIsNone(c['guidance']['canonical_next_action'])
 def test_unknown(self): self.assertIsNone(guidance(summary(),'unknown')['optional_family'])
if __name__=='__main__': unittest.main()

class RealCatalogTests(unittest.TestCase):
 def test_real_catalog(self):
  from app.services.learning_studio.discovery_g import Catalog
  from pathlib import Path
  c=Catalog.load(Path(__file__).resolve().parents[1]/'app/data/intake/experience_v1/mega_g')
  mid='g.dsa.012'; s=c.start(mid,'u',preview=True)
  self.assertEqual(summarize([(s,NOW)],c,'u',NOW)['stages'],[])
  m=c.missions[mid]; m.update(trust_status='TRUSTED',publication_status='PUBLISHED',canonical_skill_id='test-only')
  s=c.start(mid,'u'); wrong=next(k for k,v in c.keys[mid]['stages'][0]['options'].items() if not v['correct'])
  s=c.apply(s,'u',0,'request-1','choose',wrong)
  self.assertEqual(guidance(summarize([(s,NOW)],c,'u',NOW),mid)['mode'],'scaffold')
