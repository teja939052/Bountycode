import dataclasses,hashlib,json,unittest
from bountyops_evidence_memory import *

K=b"m"*32; H=lambda s:hashlib.sha256(s.encode()).hexdigest()
def rec(i,kind="DIAGNOSIS",commit="c1",outcome="DIAGNOSED",tags=("mod:add",),t=10):
 return EvidenceRecord(f"rec{i}",kind,commit,H("artifact"+str(i)),H("policy"+str(i)),outcome,tuple(sorted(tags)),f"trusted summary {i}",t+i)

class EvidenceMemoryTests(unittest.TestCase):
 def setUp(self): self.s=TrustedEvidenceMemory(K,max_results=4); self.m=self.s.build((rec(1),rec(2,"REPAIR_DECISION","c2","ACCEPTED",("mod:add","repair")),rec(3,"VERIFICATION","c2","PASS",("mod:other",))))
 def test_round_trip(self): self.assertEqual(len(self.s.inspect(self.m)["records"]),3)
 def test_deterministic_build(self):
  records=(rec(1),rec(2,"REPAIR_DECISION","c2","ACCEPTED",("mod:add","repair")),rec(3,"VERIFICATION","c2","PASS",("mod:other",)))
  self.assertEqual(self.s.build(tuple(reversed(records))).report,self.m.report)
 def test_duplicate_id_rejected(self):
  with self.assertRaises(ValueError): self.s.build((rec(1),rec(1)))
 def test_tampered_memory_rejected(self): self.assertIsNone(self.s.inspect(dataclasses.replace(self.m,report=self.m.report+b"x")))
 def test_wrong_key_rejected(self): self.assertIsNone(TrustedEvidenceMemory(b"x"*32,max_results=4).inspect(self.m))
 def test_tag_retrieval(self):
  c=self.s.retrieve(self.m,tags=("mod:add",),issued_at=99); r=json.loads(c.report); self.assertEqual([x["record_id"] for x in r["results"]],["rec2","rec1"])
 def test_filters(self):
  c=self.s.retrieve(self.m,tags=("mod:add",),kinds=("REPAIR_DECISION",),outcomes=("ACCEPTED",),issued_at=99); self.assertEqual(json.loads(c.report)["results"][0]["record_id"],"rec2")
 def test_current_commit_only_boosts_not_trusts(self):
  c=self.s.retrieve(self.m,tags=("mod:add",),current_commit="c1",issued_at=99); r=json.loads(c.report); self.assertEqual(r["results"][0]["record_id"],"rec1"); self.assertTrue(r["results"][0]["same_commit"]); self.assertTrue(r["results"][1]["historical_only"])
 def test_memory_never_verifies_or_authorizes(self):
  r=json.loads(self.s.retrieve(self.m,tags=("mod:add",),issued_at=99).report); self.assertFalse(r["may_verify"]); self.assertFalse(r["may_change_policy"]); self.assertFalse(r["release_authorized"])
 def test_context_tamper_rejected(self):
  c=self.s.retrieve(self.m,tags=("mod:add",),issued_at=99); self.assertIsNone(self.s.inspect_context(self.m,dataclasses.replace(c,mac="0"*64),tags=("mod:add",),issued_at=99))
 def test_query_mismatch_rejected(self):
  c=self.s.retrieve(self.m,tags=("mod:add",),issued_at=99); self.assertIsNone(self.s.inspect_context(self.m,c,tags=("repair",),issued_at=99))
 def test_unknown_tag_empty_not_guess(self): self.assertEqual(json.loads(self.s.retrieve(self.m,tags=("none",),issued_at=99).report)["results"],[])
 def test_limit_enforced(self): self.assertEqual(len(json.loads(self.s.retrieve(self.m,tags=("mod:add",),limit=1,issued_at=99).report)["results"]),1)
 def test_invalid_record_rejected(self):
  with self.assertRaises(ValueError): EvidenceRecord("x","BAD","c",H("a"),H("p"),"PASS",(),"s",1)
 def test_policy_binding(self): self.assertNotEqual(TrustedEvidenceMemory(K,max_results=3).policy_sha256,self.s.policy_sha256)
 def test_record_hash_binds_provenance(self): self.assertNotEqual(rec(1).sha256,dataclasses.replace(rec(1),commit="other").sha256)

if __name__=="__main__":unittest.main()
