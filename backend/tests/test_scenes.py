import json, pathlib, sys, unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'app/services/learning_studio'))
from scenes import project_scene
class Tests(unittest.TestCase):
 def test_all(self):
  records=json.loads((pathlib.Path(__file__).parent/'fixtures.json').read_text())
  self.assertEqual(len(records),52)
  for r in records:
   with self.subTest(id=r['id']):
    with self.assertRaises(PermissionError):project_scene(r,'1')
    s=project_scene(dict(r,trust_state='TRUSTED',publication_state='PUBLISHED'),'1')
    self.assertEqual(len(s['frames']),5)
    self.assertEqual(s['frames'][3]['output'],r['worked_example']['expected_output'])
    self.assertNotIn('quiz',s);self.assertNotIn('independent',s)
if __name__=='__main__':unittest.main()
