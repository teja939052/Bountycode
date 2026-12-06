import unittest,json
from dataclasses import asdict
from app.services.learning_studio.discovery_g import Session
from app.services.learning_studio.discovery_h import digest,restore
class TestH(unittest.TestCase):
 def test_roundtrip(self):
  s=Session('id','u','m','v',False,observations=({'correct':False},),last_request=('req',0,'choose','a'))
  self.assertEqual(restore(json.dumps(asdict(s))),s)
 def test_fingerprint_stable(self):
  self.assertEqual(digest({'a':1,'b':2}),digest({'b':2,'a':1}))
 def test_fingerprint_changes(self):
  self.assertNotEqual(digest([0,'choose','a']),digest([0,'choose','b']))
if __name__=='__main__': unittest.main()
