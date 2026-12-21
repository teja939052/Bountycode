import json,subprocess,tempfile,unittest
from dataclasses import replace
from pathlib import Path
from bountyops_repository import Repository
from bountyops_heldout_evaluation import *
class HeldoutEvaluationTests(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();p=Path(self.t.name)/"foreign_calc";p.mkdir();self.p=p
  subprocess.run(["git","init","-q",str(p)],check=True);subprocess.run(["git","-C",str(p),"config","user.email","heldout@example.invalid"],check=True);subprocess.run(["git","-C",str(p),"config","user.name","Held Out"],check=True)
  (p/"core.py").write_text("def normalize(x):\n return x.strip().lower()\n\ndef score(x):\n return len(normalize(x))\n")
  (p/"service.py").write_text("import core\ndef rank(name):\n return core.score(name)\n")
  subprocess.run(["git","-C",str(p),"add","."],check=True);subprocess.run(["git","-C",str(p),"commit","-qm","heldout"],check=True)
  self.commit=subprocess.check_output(["git","-C",str(p),"rev-parse","HEAD"],text=True).strip();self.repo=Repository(p);self.e=HeldoutRepositoryEvaluator(b"h"*32)
  self.case=HeldoutCase("foreign-calc-001","python",self.commit,("core.py","service.py"),("core:normalize","core:score","service:rank"),(('core:score','core:normalize','call'),('service:<module>','core:<module>','import'),('service:rank','core:score','call')))
 def tearDown(self):self.t.cleanup()
 def test_heldout_python_passes(self):self.assertEqual(self.e.inspect(self.e.evaluate(self.repo,self.case))["status"],"PASS")
 def test_deterministic_report(self):self.assertEqual(self.e.evaluate(self.repo,self.case),self.e.evaluate(self.repo,self.case))
 def test_wrong_symbol_oracle_fails(self):
  c=replace(self.case,expected_symbols=("core:normalize",));self.assertEqual(self.e.inspect(self.e.evaluate(self.repo,c))["status"],"FAIL")
 def test_wrong_edge_oracle_fails(self):
  c=replace(self.case,expected_edges=());self.assertEqual(self.e.inspect(self.e.evaluate(self.repo,c))["status"],"FAIL")
 def test_typescript_is_honestly_unsupported(self):
  c=replace(self.case,language="typescript");x=self.e.inspect(self.e.evaluate(self.repo,c));self.assertEqual(x["status"],"UNSUPPORTED");self.assertFalse(x["passed"])
 def test_javascript_is_honestly_unsupported(self):self.assertEqual(self.e.inspect(self.e.evaluate(self.repo,replace(self.case,language="javascript")))["status"],"UNSUPPORTED")
 def test_unsupported_does_not_run_python_intelligence(self):
  c=replace(self.case,language="typescript",allowed_paths=("missing.ts",));self.assertEqual(self.e.inspect(self.e.evaluate(self.repo,c))["status"],"UNSUPPORTED")
 def test_bountyops_marker_rejected(self):
  with self.assertRaises(ValueError):self.e.evaluate(self.repo,replace(self.case,case_id="bountyops-heldout"))
 def test_bountycode_path_marker_rejected(self):
  with self.assertRaises(ValueError):self.e.evaluate(self.repo,replace(self.case,allowed_paths=("bountycode.py",)))
 def test_nonheldout_case_rejected(self):
  with self.assertRaises(ValueError):HeldoutCase("foreign-calc-001","python",self.commit,("core.py",),(),(),"development")
 def test_tampered_report_rejected(self):
  x=self.e.evaluate(self.repo,self.case);self.assertIsNone(self.e.inspect(replace(x,report=x.report+b"x")))
 def test_tampered_digest_rejected(self):
  x=self.e.evaluate(self.repo,self.case);self.assertIsNone(self.e.inspect(replace(x,sha256="0"*64)))
 def test_foreign_key_rejected(self):self.assertIsNone(HeldoutRepositoryEvaluator(b"z"*32).inspect(self.e.evaluate(self.repo,self.case)))
 def test_foreign_policy_rejected(self):self.assertIsNone(HeldoutRepositoryEvaluator(b"h"*32,forbidden_markers=("different",)).inspect(self.e.evaluate(self.repo,self.case)))
 def test_release_authority_absent(self):
  x=self.e.evaluate(self.repo,self.case);self.assertFalse(x.release_authorized);self.assertFalse(self.e.inspect(x)["release_authorized"])
 def test_summary_counts(self):
  a=self.e.evaluate(self.repo,self.case);b=self.e.evaluate(self.repo,replace(self.case,language="typescript"));s=self.e.summarize((a,b));self.assertEqual((s["passed"],s["unsupported"]),(1,1));self.assertFalse(s["all_cases_passed"])
 def test_summary_failure_not_success(self):
  a=self.e.evaluate(self.repo,replace(self.case,expected_edges=()));s=self.e.summarize((a,));self.assertEqual(s["supported_pass_rate"],0);self.assertFalse(s["all_cases_passed"])
 def test_summary_rejects_tamper(self):
  a=self.e.evaluate(self.repo,self.case)
  with self.assertRaises(ValueError):self.e.summarize((replace(a,mac="0"*64),))
 def test_case_commit_is_bound(self):self.assertEqual(self.e.inspect(self.e.evaluate(self.repo,self.case))["commit"],self.commit)
 def test_intelligence_digest_recorded(self):self.assertRegex(self.e.inspect(self.e.evaluate(self.repo,self.case))["intelligence_sha256"],r"^[0-9a-f]{64}$")
 def test_no_release_surface(self):
  names=self.e.evaluate.__code__.co_varnames+self.e.summarize.__code__.co_varnames
  for x in ("deploy","release","authorize","production"):self.assertNotIn(x,names)
if __name__=="__main__":unittest.main()
