import pathlib,sys,unittest,copy
ROOT=pathlib.Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'backend/app/services/learning_studio'))
from discovery_g import Catalog,DiscoveryError,StaleRevision,journey_projection
C=Catalog.load(ROOT/'backend/app/data/intake/experience_v1/mega_g')
class Tests(unittest.TestCase):
 def start(self): return C.start(next(iter(C.missions)),'u',preview=True)
 def apply(self,s,a,c=None): return C.apply(s,'u',s.revision,'request-'+str(s.revision),a,c)
 def test_draft_blocked(self):
  self.assertEqual(C.list(),[])
  with self.assertRaises(DiscoveryError): C.start(next(iter(C.missions)),'u')
 def test_trust_requires_mapping(self):
  m=copy.deepcopy(next(iter(C.missions.values())));m.update(trust_status='TRUSTED',publication_status='PUBLISHED'); self.assertFalse(C.eligible(m));m['canonical_skill_id']='skill.x';self.assertTrue(C.eligible(m))
 def test_ownership(self):
  with self.assertRaises(DiscoveryError): C.view(self.start(),'other')
 def test_revision(self):
  s=self.apply(self.start(),'hint')
  with self.assertRaises(StaleRevision): C.apply(s,'u',0,'other-request','hint')
 def test_retry(self):
  s=self.start();a=self.apply(s,'hint');self.assertIs(C.apply(a,'u',0,'request-0','hint'),a)
  with self.assertRaises(DiscoveryError): C.apply(a,'u',0,'request-0','next')
 def test_hints(self):
  s=self.start();self.assertEqual(C.view(s,'u')['hints'],[]);s=self.apply(s,'hint');self.assertEqual(len(C.view(s,'u')['hints']),1);s=self.apply(s,'hint');self.assertEqual(len(C.view(s,'u')['hints']),2)
  with self.assertRaises(DiscoveryError): self.apply(s,'hint')
 def test_no_skip(self):
  with self.assertRaises(DiscoveryError): self.apply(self.start(),'next')
 def test_invalid_choice(self):
  with self.assertRaises(DiscoveryError): self.apply(self.start(),'choose','unknown')
 def test_public_payload_no_keys(self):
  v=C.view(self.start(),'u');self.assertNotIn('correct',str(v['activity']));self.assertNotIn('observations',v);self.assertNotIn('keys',v)
 def test_every_mission_every_distractor_and_transfer(self):
  count=0
  for mid in C.missions:
   s=C.start(mid,'u',preview=True)
   for ks in C.keys[mid]['stages']:
    for oid,o in ks['options'].items():
     if not o['correct']:
      s=self.apply(s,'choose',oid);self.assertFalse(s.solved);self.assertEqual(s.feedback,o['feedback']);self.assertEqual(s.observations[-1]['scope'],'coaching_only');count+=1
    s=self.apply(s,'hint');s=self.apply(s,'hint');good=next(oid for oid,o in ks['options'].items() if o['correct']);s=self.apply(s,'choose',good);self.assertTrue(s.solved);s=self.apply(s,'next')
   self.assertTrue(s.complete);v=C.view(s,'u');self.assertEqual(v['summary']['first_choice_successes'],0);self.assertEqual(v['summary']['assisted_stages'],4)
  self.assertEqual(count,224)
 def test_all_independent_first_choices(self):
  for mid in C.missions:
   s=C.start(mid,'u',preview=True)
   for ks in C.keys[mid]['stages']:
    s=self.apply(s,'choose',next(oid for oid,o in ks['options'].items() if o['correct']));s=self.apply(s,'next')
   self.assertEqual(C.view(s,'u')['summary']['first_choice_successes'],4)
 def test_projection_no_reorder(self):
  p=journey_projection({'items':[{'id':'a','private_answer':'x'},{'id':'b'}],'next_action_id':'b','raw':'x'});self.assertEqual([x['id'] for x in p['items']],['a','b']);self.assertNotIn('raw',p);self.assertNotIn('private_answer',p['items'][0])
 def test_projection_missing_action(self):
  with self.assertRaises(DiscoveryError):journey_projection({'items':[],'next_action_id':'x'})
 def test_version_changed(self):
  s=self.start();other=copy.deepcopy(C);other.versions[s.mission_id]='changed'
  with self.assertRaises(DiscoveryError):other.view(s,'u')
if __name__=='__main__':unittest.main()
