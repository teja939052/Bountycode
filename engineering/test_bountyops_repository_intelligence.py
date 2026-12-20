import json,subprocess,tempfile,unittest
from dataclasses import replace
from pathlib import Path
from bountyops_repository import Repository,FilePolicy
from bountyops_repository_intelligence import RepositoryIntelligenceEngine
class IntelligenceTests(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory(); p=Path(self.t.name)/"r";p.mkdir()
  subprocess.run(["git","init","-q",str(p)],check=True); subprocess.run(["git","-C",str(p),"config","user.email","x@y"],check=True);subprocess.run(["git","-C",str(p),"config","user.name","T"],check=True)
  (p/"maths.py").write_text("def inc(x):\n return x+1\n\ndef twice(x):\n return inc(x)*2\n")
  (p/"app.py").write_text("import maths\ndef calc(x):\n return maths.twice(x)\n\ndef spare():\n return 7\n")
  subprocess.run(["git","-C",str(p),"add","."],check=True);subprocess.run(["git","-C",str(p),"commit","-qm","b"],check=True)
  self.repo=Repository(p);self.commit=subprocess.check_output(["git","-C",str(p),"rev-parse","HEAD"],text=True).strip();self.policy=FilePolicy(("app.py","maths.py"));self.e=RepositoryIntelligenceEngine()
 def tearDown(self):self.t.cleanup()
 def test_deterministic(self):
  a=self.e.analyze(self.repo,self.commit,self.policy);b=self.e.analyze(self.repo,self.commit,self.policy);self.assertEqual(a,b)
 def test_symbols(self):
  r=json.loads(self.e.analyze(self.repo,self.commit,self.policy).report);self.assertEqual({x["name"] for x in r["symbols"]},{"calc","spare","inc","twice"})
 def test_cross_module_call(self):
  r=json.loads(self.e.analyze(self.repo,self.commit,self.policy).report);self.assertIn({"source":"app:calc","target":"maths:twice","kind":"call"},r["edges"])
 def test_local_call(self):
  r=json.loads(self.e.analyze(self.repo,self.commit,self.policy).report);self.assertIn({"source":"maths:twice","target":"maths:inc","kind":"call"},r["edges"])
 def test_import_edge(self):
  r=json.loads(self.e.analyze(self.repo,self.commit,self.policy).report);self.assertIn({"source":"app:<module>","target":"maths:<module>","kind":"import"},r["edges"])
 def test_impact_dependencies(self):
  i=self.e.analyze(self.repo,self.commit,self.policy);x=self.e.impact(i,commit=self.commit,policy=self.policy,seeds=("app:calc",)); sy=[v["symbol"] for v in x["context"]];self.assertIn("maths:twice",sy);self.assertIn("maths:inc",sy)
 def test_impact_dependents(self):
  i=self.e.analyze(self.repo,self.commit,self.policy);x=self.e.impact(i,commit=self.commit,policy=self.policy,seeds=("maths:twice",));self.assertIn("app:calc",[v["symbol"] for v in x["context"]])
 def test_distance(self):
  i=self.e.analyze(self.repo,self.commit,self.policy);x=self.e.impact(i,commit=self.commit,policy=self.policy,seeds=("app:calc",));d={v["symbol"]:v["distance"] for v in x["context"]};self.assertEqual(d["app:calc"],0);self.assertEqual(d["maths:twice"],1)
 def test_unknown_seed_rejected(self):
  i=self.e.analyze(self.repo,self.commit,self.policy)
  with self.assertRaises(ValueError):self.e.impact(i,commit=self.commit,policy=self.policy,seeds=("no:x",))
 def test_tamper_rejected(self):
  i=self.e.analyze(self.repo,self.commit,self.policy);self.assertIsNone(self.e.inspect(replace(i,sha256="0"*64),commit=self.commit,policy=self.policy))
 def test_foreign_commit_rejected(self):
  i=self.e.analyze(self.repo,self.commit,self.policy);self.assertIsNone(self.e.inspect(i,commit="0"*40,policy=self.policy))
 def test_foreign_policy_rejected(self):
  i=self.e.analyze(self.repo,self.commit,self.policy);self.assertIsNone(self.e.inspect(i,commit=self.commit,policy=FilePolicy(("app.py",))))
 def test_context_bound(self):
  e=RepositoryIntelligenceEngine(max_context_symbols=1);i=e.analyze(self.repo,self.commit,self.policy);x=e.impact(i,commit=self.commit,policy=self.policy,seeds=("app:calc",));self.assertEqual(len(x["context"]),1);self.assertTrue(x["truncated"])
 def test_depth_bound(self):
  e=RepositoryIntelligenceEngine(max_depth=1);i=e.analyze(self.repo,self.commit,self.policy);x=e.impact(i,commit=self.commit,policy=self.policy,seeds=("app:calc",));self.assertNotIn("maths:inc",[v["symbol"] for v in x["context"]])
 def test_release_authority_absent(self):
  i=self.e.analyze(self.repo,self.commit,self.policy);self.assertFalse(i.release_authorized);self.assertFalse(json.loads(i.report)["release_authorized"]);self.assertFalse(self.e.impact(i,commit=self.commit,policy=self.policy,seeds=("app:calc",))["release_authorized"])
 def test_no_write_or_command_surface(self):
  names=self.e.analyze.__code__.co_varnames+self.e.impact.__code__.co_varnames
  for x in ("replacement","patch","command","argv","release_authorized"):self.assertNotIn(x,names)
if __name__=="__main__":unittest.main()
