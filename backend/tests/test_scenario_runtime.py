import unittest
from app.services.learning_studio.scenario_runtime import *
class Tests(unittest.TestCase):
  def test_all(self):
   for key,l in LESSONS.items():
    self.assertEqual(len(set(q['prompt'] for q in l['questions'])),2)
    for seed in range(10):
     s=act(start(key,seed),'begin'); self.assertNotIn('correct',view(s)); wrong=next(i for i,x in enumerate(s['orders'][0]) if x!=0)
     s=act(s,'answer',wrong);self.assertEqual(s['phase'],'repair');s=act(s,'continue');s=act(s,'hint');s=act(s,'hint');self.assertRaises(ValueError,act,s,'hint');s=act(s,'answer',s['orders'][0].index(0));self.assertEqual(s['phase'],'transfer');s=act(s,'answer',s['orders'][1].index(0));self.assertEqual(s['phase'],'review')
  def test_invalid(self):
   s=start(next(iter(LESSONS)),1);self.assertRaises(ValueError,act,s,'answer',0);self.assertRaises(ValueError,start,'missing',1)
if __name__ == '__main__':unittest.main()
