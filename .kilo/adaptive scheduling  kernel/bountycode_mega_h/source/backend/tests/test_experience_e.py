import unittest
from app.services.learning_studio.experience_e import *
class TestExperience(unittest.TestCase):
 def test_draft(self): self.assertIsNone(lesson_projection({'trust_status':'UNVERIFIED'},'x'))
 def test_wrong_skill(self): self.assertIsNone(lesson_projection({'canonical_skill_id':'y','trust_status':'TRUSTED','publication_status':'PUBLISHED'},'x'))
 def test_unpublished(self): self.assertFalse(published({'trust_status':'TRUSTED','publication_status':'UNPUBLISHED'}))
 def test_projection(self):
  r=dict(planning_id='p',topic='t',domain='d',concept='c',trace=[],activities=[],canonical_skill_id='x',trust_status='TRUSTED',publication_status='PUBLISHED',reference='secret')
  self.assertNotIn('reference',lesson_projection(r,'x'))
 def test_tutor(self):
  l=dict(topic='t',concept='c',activities=[dict(id='a',prompt='p')]);self.assertEqual(tutor_context(l,'a',1,['h1','h2'])['hints'],['h1'])
 def test_bad_activity(self):
  with self.assertRaises(ValueError): tutor_context({'activities':[]},'a',0,[])
 def test_bad_hint(self):
  with self.assertRaises(ValueError): tutor_context({},'a',3,[])
 def test_missing(self): self.assertIsNone(journey_projection({}, {}, {})['xp'])
 def test_no_fake_rewards(self): self.assertIsNone(journey_projection({}, {}, {'xp':float('nan')})['xp'])
 def test_scheduler_passthrough(self): self.assertEqual(journey_projection({'next_action':'a'}, {}, {})['next_action'],'a')
