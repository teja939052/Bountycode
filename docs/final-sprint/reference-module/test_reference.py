"""Test synthetic reference data and real trusted Java fixtures. No app/db access."""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
PACKAGE = json.loads((HERE / "lesson-package.reference.json").read_text())
ASSESSES = json.loads((HERE / "assessment-fixtures.test-only.json").read_text())
ORACLE = json.loads((HERE / "trace-oracle.test-only.json").read_text())

def java(*args, stdin=None):
    if not shutil.which("java"):
        raise unittest.SkipTest("Java JDK/source launcher unavailable")
    p = subprocess.run(["java", *map(str,args)], input=stdin, text=True, capture_output=True, timeout=35)
    if p.returncode:
        raise AssertionError(f"Java failed: {p.stderr}")
    return p.stdout.splitlines()

def grid(rows, cols, inclusive=False):
    return [(i,j) for i in range(rows) for j in range(cols + int(inclusive))]

def expected_output(rows, cols, inclusive=False):
    pairs = grid(rows, cols, inclusive)
    return [f"{i},{j}" for i,j in pairs] + [f"count={len(pairs)}"]

class Check(unittest.TestCase):
    def test_authored_reference_contract(self):
        self.assertEqual([x["intent"] for x in PACKAGE["activities"]],
            ["feel","discover","predict","construct","debug","transfer","retrieve","compare"])
        self.assertEqual(PACKAGE["skill_id"], ASSESSES["skill_id"])
        self.assertEqual(PACKAGE["content_version"], ASSESSES["content_version"])
        self.assertEqual(len({x["id"] for x in PACKAGE["activities"]}),8)
        self.assertEqual({x["assessment_ref"] for x in PACKAGE["activities"] if x["scored"]},
                         {x["id"] for x in ASSESSES["formative"]})
        for item in PACKAGE["activities"]:
            self.assertTrue(item["hints"])
            self.assertEqual(item["scored"], bool(item["assessment_ref"]))
        public = json.dumps(PACKAGE)
        for item in ASSESSES["independent"]+ASSESSES["retests"]+[ASSESSES["delayed"]]:
            self.assertNotIn(item["id"],public)
            self.assertNotIn(item["prompt"],public)
        self.assertEqual(PACKAGE["personalization_metadata"]["publication_status"],"UNPUBLISHED")

    def test_independent_and_repair_families(self):
        independent, retests = ASSESSES["independent"], ASSESSES["retests"]
        self.assertEqual([x["answer"] for x in independent],[5*len(range(7)), 4*len(range(2,5))])
        self.assertEqual([x["answer"] for x in retests],[3*len(range(2,8,2)),5*len(range(10,6,-2)),7*len(range(1,8,2)),sum(range(1,5))])
        self.assertEqual(ASSESSES["delayed"]["answer"],sum([2,4,6]))
        items=independent+retests+[ASSESSES["delayed"]]
        self.assertEqual(len(items),len({x["family"] for x in items}))
        self.assertEqual({x["retest_id"] for x in ASSESSES["repair"]},{x["id"] for x in retests})
        self.assertEqual({x["misconception"] for x in ASSESSES["repair"]},set(PACKAGE["misconception_ids"]))
        self.assertTrue(all(x["completion"]=="formative_only" for x in ASSESSES["repair"]))

    def test_trace_oracle(self):
        for key, inclusive in [("normal_frames",False),("broken_frames",True)]:
            frames=ORACLE[key]
            self.assertEqual([(x["i"],x["j"]) for x in frames],grid(2,3,inclusive))
            self.assertEqual([x["count"] for x in frames],list(range(1,len(frames)+1)))
        first=next(x for x in ORACLE["broken_frames"] if not x["valid"])
        self.assertEqual((first["i"],first["j"]),(0,3))

    def test_actual_jdk_ast_diagnostics_and_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/"Main.java"
            for field, condition, inclusive in [
                ("reference_source","j < cols",False),
                ("logical_error_source","j <= cols",True)]:
                f.write_text(ASSESSES["coding"][field])
                ast=java(HERE / "ReferenceAstCheck.java", f, condition)
                self.assertTrue(any("source="+condition+" line=6" in x for x in ast))
                self.assertEqual(java(f),expected_output(2,3,inclusive))
            f.write_text(ASSESSES["coding"]["syntax_error_source"])
            self.assertTrue(any("diagnostic ERROR line=8" in x for x in java(HERE / "ReferenceAstCheck.java",f,"SYNTAX_ERROR")))
            for case in ASSESSES["coding"]["cases"]:
                rows, cols=case["input"]
                fixed=ASSESSES["coding"]["reference_source"].replace("int rows = 2, cols = 3;",f"int rows = {rows}, cols = {cols};")
                f.write_text(fixed)
                self.assertEqual(java(f),expected_output(rows,cols))
                self.assertEqual(rows*cols,case["expected_count"])

if __name__ == "__main__":
    unittest.main(verbosity=2)
