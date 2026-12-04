import unittest
from app.services.learning_studio.workshop import *
from app.services.learning_studio.workshop_store import WorkshopStore
class WorkshopTests(unittest.TestCase):
  def test_all(self):
   self.assertEqual(len(LESSONS),32)
   for key,l in LESSONS.items():
    s=start(key,5);self.assertNotIn('correct',view(s));s=act(s,'begin');self.assertIsNone(view(s)['example']);self.assertEqual(set(s['tiles']),set(s['mapping']))
    for i in range(len(l['parts'])):s=act(s,'select',next(k for k,v in s['mapping'].items() if v==i))
    s=act(s,'submit');self.assertEqual(s['phase'],'debug');self.assertNotIn('correct',view(s));s=act(s,'answer',l['correct']);self.assertEqual(s['phase'],'review')
  def test_wrong(self):
   for key,l in LESSONS.items():
    s=act(start(key,0),'begin');s=act(s,'select',next(k for k,v in s['mapping'].items() if v==len(l['parts'])));s=act(s,'submit');self.assertEqual(s['phase'],'construct');s=act(s,'undo');self.assertFalse(s['selected']);s=act(s,'hint');s=act(s,'hint');self.assertRaises(ValueError,act,s,'hint')
  def test_owner_replay(self):
   store=WorkshopStore();v=store.create('a',next(iter(LESSONS)),0);sid=v['session'];self.assertRaises(KeyError,store.action,'b',sid,'begin',None,'1');a=store.action('a',sid,'begin',None,'1');self.assertEqual(a,store.action('a',sid,'begin',None,'1'));self.assertRaises(ValueError,store.action,'a',sid,'clear',None,'1')
  def test_invalid(self):
   s=start(next(iter(LESSONS)),0);self.assertRaises(ValueError,act,s,'answer',0);s=act(s,'begin');self.assertRaises(ValueError,act,s,'select',True);self.assertRaises(ValueError,act,s,'select',100)

if __name__ == '__main__':unittest.main()
