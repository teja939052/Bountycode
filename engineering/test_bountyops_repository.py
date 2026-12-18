import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from dataclasses import replace
from unittest.mock import patch

from bountyops_authority import canonical
from bountyops_repository import FilePolicy, Repository, Candidate, build


class RepositoryTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.git("init","-q","-b","main")
        self.git("config","user.name","Fixture")
        self.git("config","user.email","fixture@example.invalid")
        self.write("src/math.py","def twice(x):\n    return x*2\n")
        self.write("src/view.ts","export const n = 1;\n")
        self.write("src/test_math.py","assert True\n")
        self.write("engineering/gate.py","pass\n")
        self.write(".github/workflows/test.py","pass\n")
        self.write("src/auth.py","pass\n")
        self.write("src/secret.py","pass\n")
        self.write("src/raw.py",b"\xff\x00")
        self.write("src/crlf.py",b"x=1\r\n")
        self.write("src/exec.py","print(1)\n")
        (self.root/"src/exec.py").chmod(0o755)
        (self.root/"src/link.py").symlink_to("math.py")
        self.git("add",".")
        self.git("commit","-qm","base")
        self.commit=self.git("rev-parse","HEAD").strip()
        self.repo=Repository(self.root)
        self.policy=FilePolicy(("src/math.py","src/view.ts"))

    def git(self,*args):
        return subprocess.run(["git","-C",str(self.root),*args],check=True,
                              stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True).stdout

    def write(self,path,data):
        full=self.root/path
        full.parent.mkdir(parents=True,exist_ok=True)
        full.write_bytes(data.encode() if isinstance(data,str) else data)

    def draft(self, *replacements, policy=None, commit=None):
        policy=policy or self.policy
        snapshot=self.repo.inspect(commit or self.commit,policy)
        files={f.path:f for f in snapshot.files}
        return canonical({"schema":1,"changes":[
            {"path":name,"before_sha256":files[name].sha256,"replacement":text}
            for name,text in replacements]})

    def sample(self):
        draft=self.draft(("src/math.py","def twice(x):\n    return 2*x\n"))
        return self.repo.create(self.commit,self.policy,draft)

    def test_pinned_commit_and_file_identity(self):
        snapshot=self.repo.inspect(self.commit,self.policy)
        self.assertEqual(snapshot.commit,self.commit)
        self.assertEqual([f.path for f in snapshot.files],["src/math.py","src/view.ts"])
        for f in snapshot.files:
            self.assertEqual(f.git_blob,self.git("rev-parse",f"{self.commit}:{f.path}").strip())
            self.assertEqual(f.sha256,hashlib.sha256(f.content).hexdigest())

    def test_dirty_worktree_never_used(self):
        self.write("src/math.py","dirty working file\n")
        snapshot=self.repo.inspect(self.commit,self.policy)
        self.assertIn(b"return x*2",snapshot.files[0].content)
        self.assertNotIn(b"dirty",snapshot.files[0].content)

    def test_pinned_old_commit_not_latest_head(self):
        self.write("src/math.py","different\n")
        self.git("add","src/math.py")
        self.git("commit","-qm","new")
        self.assertNotEqual(self.git("rev-parse","HEAD").strip(),self.commit)
        self.assertIn(b"return x*2",self.repo.inspect(self.commit,self.policy).files[0].content)

    def test_no_worktree_index_ref_or_object_modification(self):
        self.write("src/view.ts","dirty\n")
        before_status=self.git("status","--porcelain")
        before_index=(self.root/".git/index").read_bytes()
        refs=self.git("show-ref")
        objects=sorted(str(p.relative_to(self.root)) for p in (self.root/".git/objects").rglob("*") if p.is_file())
        artifact=self.sample()
        self.assertEqual(self.repo.replay(self.commit,self.policy,artifact),artifact)
        self.assertEqual(self.git("status","--porcelain"),before_status)
        self.assertEqual((self.root/".git/index").read_bytes(),before_index)
        self.assertEqual(self.git("show-ref"),refs)
        self.assertEqual(sorted(str(p.relative_to(self.root)) for p in (self.root/".git/objects").rglob("*") if p.is_file()),objects)
        self.assertEqual((self.root/"src/view.ts").read_text(),"dirty\n")

    def test_candidate_manifest_diff_and_impact(self):
        candidate=self.sample()
        record=json.loads(candidate.manifest)
        self.assertEqual(record["base_commit"],self.commit)
        self.assertEqual(record["policy_sha256"],self.policy.sha256)
        self.assertEqual((candidate.changed_files,candidate.added_lines,candidate.removed_lines),(1,1,1))
        self.assertIn("-    return x*2",candidate.diff)
        self.assertIn("+    return 2*x",candidate.diff)
        self.assertEqual(record["changes"][0]["after_sha256"],
                         hashlib.sha256(b"def twice(x):\n    return 2*x\n").hexdigest())
        self.assertFalse(candidate.release_authorized)

    def test_deterministic_order_independent_draft(self):
        changes=(("src/view.ts","export const n = 2;\n"),("src/math.py","x=1\n"))
        a=self.repo.create(self.commit,self.policy,self.draft(*changes))
        b=self.repo.create(self.commit,self.policy,self.draft(*reversed(changes)))
        self.assertEqual(a,b)

    def test_invalid_revision_or_non_commit_rejected(self):
        blob=self.repo.inspect(self.commit,self.policy).files[0].git_blob
        for ref in ("HEAD","main","--help","a"*39,blob,"f"*40):
            with self.subTest(ref=ref),self.assertRaises(ValueError):
                self.repo.inspect(ref,self.policy)

    def test_protected_paths_rejected(self):
        for name in ("../src/math.py","/src/math.py","src/../math.py","src//math.py",
                     "src/./math.py","src\\math.py","C:/src/math.py",".git/hooks/x.py",
                     ".github/workflows/test.py","engineering/gate.py","src/test_math.py",
                     "src/x.test.ts","src/auth.py","src/secret.py","src/credentials.py",
                     "src/deploy.py","src/con.py","src/a./x.py","src/package.json",
                     "infra/x.py","src/.env.py","src/app.config.ts","src/CON.foo.py"):
            with self.subTest(name=name),self.assertRaises(ValueError):
                FilePolicy((name,))

    def test_existing_regular_file_only(self):
        for path in ("src/link.py","src/exec.py","src/missing.py","src/raw.py","src/crlf.py"):
            with self.subTest(path=path),self.assertRaises(ValueError):
                self.repo.inspect(self.commit,FilePolicy((path,)))

    def test_submodule_gitlink_rejected(self):
        self.git("update-index","--add","--cacheinfo",f"160000,{self.commit},src/sub.py")
        self.git("commit","-qm","gitlink")
        with self.assertRaises(ValueError):
            self.repo.inspect(self.git("rev-parse","HEAD").strip(),FilePolicy(("src/sub.py",)))

    def test_case_colliding_tree_entries_rejected(self):
        self.write("src/MATH.py","x=1\n")
        self.git("add","src/MATH.py")
        self.git("commit","-qm","case conflict")
        with self.assertRaises(ValueError):
            self.repo.inspect(self.git("rev-parse","HEAD").strip(),self.policy)

    def test_case_colliding_directory_prefix_rejected(self):
        self.write("SRC/other.py","x=1\n")
        self.git("add","SRC/other.py")
        self.git("commit","-qm","directory conflict")
        with self.assertRaises(ValueError):
            self.repo.inspect(self.git("rev-parse","HEAD").strip(),self.policy)

    def test_inherited_git_environment_not_used(self):
        with patch.dict(os.environ,{"GIT_DIR":"/nonexistent","GIT_INDEX_FILE":"/nonexistent",
                                    "GIT_CONFIG_COUNT":"1","GIT_CONFIG_KEY_0":"core.bare",
                                    "GIT_CONFIG_VALUE_0":"true"}):
            self.assertEqual(self.repo.inspect(self.commit,self.policy).commit,self.commit)

    def test_case_colliding_allowlist_rejected(self):
        with self.assertRaises(ValueError):
            FilePolicy(("src/math.py","src/MATH.py"))

    def test_invalid_policy_budget_rejected(self):
        for kwargs in ({"max_changes":True},{"max_blob_bytes":0},{"max_replacement_bytes":262145},
                       {"max_changed_lines":0}):
            with self.assertRaises(ValueError):
                FilePolicy(("src/math.py",),**kwargs)

    def test_oversized_base_file_rejected(self):
        with self.assertRaises(ValueError):
            self.repo.inspect(self.commit,FilePolicy(("src/math.py",),max_blob_bytes=4))

    def test_stale_file_hash_rejected(self):
        draft=json.loads(self.draft(("src/math.py","x=1\n")))
        draft["changes"][0]["before_sha256"]="0"*64
        with self.assertRaises(ValueError):
            self.repo.create(self.commit,self.policy,canonical(draft))

    def test_unapproved_candidate_path_rejected(self):
        draft=json.loads(self.draft(("src/math.py","x=1\n")))
        for name in ("src/other.py","src/test_math.py","src/MATH.py","../src/math.py"):
            draft["changes"][0]["path"]=name
            with self.subTest(name=name),self.assertRaises(ValueError):
                self.repo.create(self.commit,self.policy,canonical(draft))

    def test_unknown_operation_or_fields_rejected(self):
        draft=json.loads(self.draft(("src/math.py","x=1\n")))
        for field in ("delete","rename","command","mode"):
            altered=json.loads(canonical(draft))
            altered["changes"][0][field]=True
            with self.assertRaises(ValueError):
                self.repo.create(self.commit,self.policy,canonical(altered))

    def test_duplicate_edits_rejected(self):
        draft=self.draft(("src/math.py","x=1\n"),("src/math.py","x=2\n"))
        with self.assertRaises(ValueError):
            self.repo.create(self.commit,self.policy,draft)

    def test_noop_rejected(self):
        draft=self.draft(("src/math.py","def twice(x):\n    return x*2\n"))
        with self.assertRaises(ValueError):
            self.repo.create(self.commit,self.policy,draft)

    def test_replacement_size_and_line_limits(self):
        policy=FilePolicy(("src/math.py",),max_blob_bytes=64)
        for value in ("x"*65,"\n"*1201,"x\x00","x\r\n","x\u202e"):
            with self.subTest(value=len(value)),self.assertRaises(ValueError):
                self.repo.create(self.commit,policy,self.draft(("src/math.py",value),policy=policy))

    def test_aggregate_replacement_budget(self):
        policy=replace(self.policy,max_replacement_bytes=3)
        with self.assertRaises(ValueError):
            self.repo.create(self.commit,policy,self.draft(("src/math.py","a=1\n"),
                                                          ("src/view.ts","x=2\n"),policy=policy))

    def test_changed_line_budget(self):
        policy=replace(self.policy,max_changed_lines=1)
        with self.assertRaises(ValueError):
            self.repo.create(self.commit,policy,self.draft(("src/math.py","x=1\n"),policy=policy))

    def test_change_count_budget(self):
        policy=replace(self.policy,max_changes=1)
        with self.assertRaises(ValueError):
            self.repo.create(self.commit,policy,self.draft(("src/math.py","x=1\n"),
                                                          ("src/view.ts","x=2\n"),policy=policy))

    def test_tampered_manifest_or_diff_or_status_rejected(self):
        artifact=self.sample()
        for changed in (replace(artifact,manifest=artifact.manifest+b" "),
                        replace(artifact,diff="fake"),replace(artifact,status="PASS"),
                        replace(artifact,release_authorized=True)):
            with self.subTest(changed=changed.status),self.assertRaises(ValueError):
                self.repo.replay(self.commit,self.policy,changed)

    def test_different_policy_replay_rejected(self):
        with self.assertRaises(ValueError):
            self.repo.replay(self.commit,replace(self.policy,max_changes=2),self.sample())

    def test_changed_commit_replay_rejected_even_if_files_unchanged(self):
        artifact=self.sample()
        self.git("commit","--allow-empty","-qm","other commit")
        with self.assertRaises(ValueError):
            self.repo.replay(self.git("rev-parse","HEAD").strip(),self.policy,artifact)

    def test_invalid_json_rejected(self):
        for draft in (b"",b"[]",b'{"schema":1,"schema":1,"changes":[]}',
                      b'{"schema":true,"changes":[]}',b"x"*(512*1024+1), b"NaN"):
            with self.subTest(draft=len(draft)),self.assertRaises(ValueError):
                self.repo.create(self.commit,self.policy,draft)

    def test_snapshot_policy_mismatch_rejected(self):
        snapshot=self.repo.inspect(self.commit,self.policy)
        with self.assertRaises(ValueError):
            build(snapshot,replace(self.policy,max_changes=2),self.draft(("src/math.py","x=1\n")))

    def test_replace_objects_ignored(self):
        self.write("src/math.py","replacement object\n")
        self.git("add","src/math.py")
        self.git("commit","-qm","replacement")
        other=self.git("rev-parse","HEAD").strip()
        self.git("replace",self.commit,other)
        self.assertIn(b"return x*2",self.repo.inspect(self.commit,self.policy).files[0].content)

    def test_shell_syntax_is_data_not_executed(self):
        marker=self.root/"unexpected"
        source=f"import os\nos.system('touch {marker}')\n"
        artifact=self.repo.create(self.commit,self.policy,self.draft(("src/math.py",source)))
        self.assertIn("os.system",artifact.diff)
        self.assertFalse(marker.exists())


if __name__=="__main__":
    unittest.main()
