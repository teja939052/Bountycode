import unittest, json, pathlib, sys, copy
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'app/services/learning_studio'))
from projection import project
class Test(unittest.TestCase):
 def test_all(self):
  count=0
  for r in json.loads((pathlib.Path(__file__).parent/'fixtures.json').read_text()):
   with self.assertRaises(PermissionError): project(r,'1','e')
   r=copy.deepcopy(r);r.update(trust_state='TRUSTED',publication_state='PUBLISHED') # synthetic test only
   p=project(r,'1','e'); self.assertNotIn('answer',p['quiz']);self.assertNotIn('hints',p['quiz']);self.assertNotIn('explanation',p['quiz']);self.assertEqual(p['id'],r['id']);count+=1
  self.assertEqual(count,52)
if __name__=='__main__': unittest.main()
