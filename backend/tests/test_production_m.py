import unittest,tempfile,hashlib,hmac,json,zipfile
from pathlib import Path
from production_m.release import verify,GATES
from production_m.overlay import inspect
from production_m.payment import intake,replay_status
class Tests(unittest.TestCase):
 def test_empty(self):
  self.assertEqual(len(verify('.',{},'a'*40)['blockers']),len(GATES))
 def test_evidence(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'proof';p.write_text('test output');r={g:{'status':'PASS','commit':'a'*40,'artifact':'proof','sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for g in GATES};self.assertTrue(verify(d,r,'a'*40)['eligible_for_manual_review']);self.assertFalse(verify(d,r,'a'*40)['automatic_release_approved']);p.write_text('changed');self.assertEqual(len(verify(d,r,'a'*40)['blockers']),len(GATES))
 def test_bad_commit(self):
  with self.assertRaises(ValueError):verify('.',{},'abc')
 def test_escape(self):
  with tempfile.TemporaryDirectory() as d:
   z=Path(d)/'a.zip'
   with zipfile.ZipFile(z,'w') as f:f.writestr('../evil','x')
   with self.assertRaises(ValueError):inspect(d,[z])
 def test_overlay(self):
  with tempfile.TemporaryDirectory() as d:
   a,b=Path(d)/'a.zip',Path(d)/'b.zip'
   for z,v in [(a,'a'),(b,'b')]:
    with zipfile.ZipFile(z,'w') as f:f.writestr('backend/x.py',v)
   (Path(d)/'backend').mkdir();(Path(d)/'backend/x.py').write_text('c');r=inspect(d,[a,b]);self.assertEqual(len(r['archive_conflicts']),1);self.assertEqual(r['target_conflicts'],['backend/x.py'])
 def test_payment(self):
  raw=b'{"event":"payment.captured"}';sig=hmac.new(b'secret',raw,hashlib.sha256).hexdigest();r=intake(raw,sig,'evt_1',b'secret');self.assertTrue(r['requires_provider_reconciliation']);self.assertEqual(replay_status(r,r),'duplicate');self.assertEqual(replay_status(None,r),'new')
  with self.assertRaises(ValueError):intake(raw+b' ',sig,'evt_1',b'secret')
  with self.assertRaises(ValueError):replay_status(r,{**r,'body_sha256':'bad'})
