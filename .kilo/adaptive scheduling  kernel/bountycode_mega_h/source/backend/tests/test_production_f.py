import unittest,hmac,hashlib
from datetime import datetime,timedelta,timezone
from uuid import uuid4
from app.services.production_f.guards import *
from app.services.production_f.release import *
class Guards(unittest.TestCase):
 def setUp(self):
  self.now=datetime.now(timezone.utc);self.enc={'id':'e','user_id':'u','status':'active','content_id':'c','expires_at':self.now+timedelta(minutes=1)};self.content={'id':'c','trust_status':'TRUSTED','publication_status':'PUBLISHED'}
 def test_owner(self): self.assertEqual(authorize_encounter('u',self.enc,self.content,self.now),'e')
 def test_other_user(self):
  with self.assertRaises(GuardError): authorize_encounter('other',self.enc,self.content,self.now)
 def test_draft(self):
  with self.assertRaises(GuardError): authorize_encounter('u',self.enc,dict(self.content,publication_status='UNPUBLISHED'),self.now)
 def test_expired(self):
  with self.assertRaises(GuardError): authorize_encounter('u',dict(self.enc,expires_at=self.now),self.content,self.now)
 def test_content_mismatch(self):
  with self.assertRaises(GuardError): authorize_encounter('u',self.enc,dict(self.content,id='other'),self.now)
 def test_fingerprint(self):
  e,k=str(uuid4()),str(uuid4());a=submission_payload(e,'x',k);self.assertEqual(a,submission_payload(e,'x',k));self.assertNotEqual(a['fingerprint'],submission_payload(e,'y',k)['fingerprint'])
 def test_empty(self):
  with self.assertRaises(GuardError): submission_payload(str(uuid4()),' ',str(uuid4()))
 def test_webhook(self):
  raw=b'{"event":"payment.captured"}';sig=hmac.new(b'secret',raw,hashlib.sha256).hexdigest();self.assertEqual(verify_webhook(raw,sig,b'secret')['event'],'payment.captured')
 def test_modified_webhook(self):
  raw=b'{"event":"payment.captured"}';sig=hmac.new(b'secret',raw,hashlib.sha256).hexdigest()
  with self.assertRaises(GuardError): verify_webhook(raw+b' ',sig,b'secret')
 def test_checkout(self):
  sig=hmac.new(b's',b'order_1|pay_1',hashlib.sha256).hexdigest();self.assertTrue(verify_order_checkout('order_1','pay_1',sig,b's'))
  with self.assertRaises(GuardError): verify_order_checkout('order_2','pay_1',sig,b's')
 def test_capture(self):
  o={'id':'order_1','amount':9900,'currency':'INR'};pay={'id':'pay_1','order_id':'order_1','status':'captured','amount':9900,'currency':'INR'};self.assertEqual(validate_captured_payment(pay,o),'pay_1')
  for update in ({'amount':99},{'status':'authorized'},{'currency':'USD'},{'order_id':'other'}):
   with self.assertRaises(GuardError): validate_captured_payment(dict(pay,**update),o)
 def test_judge(self): self.assertEqual(judge_request('python','print(1)','t',{'t'})['language'],'python')
 def test_unknown_test(self):
  with self.assertRaises(GuardError): judge_request('python','print(1)','x',{'t'})
 def test_release_empty(self): self.assertEqual(len(release_gate({},'abcdef0')['blockers']),len(REQUIRED))
 def test_release_stale(self):
  r={k:{'status':'PASS','commit':'abcdef0','artifact':'ci/log'} for k in REQUIRED};self.assertTrue(release_gate(r,'abcdef0')['eligible_for_manual_release_review']);self.assertFalse(release_gate(r,'abcdef1')['eligible_for_manual_release_review'])
if __name__=='__main__': unittest.main()
