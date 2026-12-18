import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from dataclasses import replace
from unittest.mock import patch

from bountyops_authority import canonical
from bountyops_repository import FilePolicy, Repository
from bountyops_workspace import CandidateWorkspace, WorkspaceError


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base=Path(self.temp.name)
        self.repo_path=self.base/"repo"
        self.repo_path.mkdir()
        self.parent=self.base/"workspaces"
        self.parent.mkdir(mode=0o700)
        self.git("init","-q","-b","main")
        self.git("config","user.name","Fixture")
        self.git("config","user.email","fixture@example.invalid")
        self.write("src/math.py","x=1\n")
        self.write("src/view.ts","export const n=1;\n")
        self.write("private.txt","not approved\n")
        self.write(".env","FAKE_TOKEN=not-approved\n")
        self.write("test/test_math.py","assert True\n")
        self.git("add",".")
        self.git("commit","-qm","base")
        self.commit=self.git("rev-parse","HEAD").strip()
        self.repo=Repository(self.repo_path)
        self.policy=FilePolicy(("src/math.py","src/view.ts"))
        snap=self.repo.inspect(self.commit,self.policy)
        self.candidate=self.repo.create(self.commit,self.policy,canonical({
            "schema":1,"changes":[{"path":"src/math.py","before_sha256":snap.files[0].sha256,
                                   "replacement":"x=2\n"}]}))

    def git(self,*args):
        return subprocess.run(["git","-C",str(self.repo_path),*args],check=True,
                              stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True).stdout

    def write(self,path,content):
        full=self.repo_path/path
        full.parent.mkdir(parents=True,exist_ok=True)
        full.write_text(content)

    def workspace(self,artifact=None,parent=None):
        return CandidateWorkspace(self.repo,self.commit,self.policy,
                                  self.candidate if artifact is None else artifact,
                                  self.parent if parent is None else parent)

    def assert_empty(self):
        self.assertEqual(list(self.parent.iterdir()),[])

    def test_materializes_changed_and_unchanged_approved_files(self):
        with self.workspace() as ws:
            self.assertEqual((ws.path/"src/math.py").read_text(),"x=2\n")
            self.assertEqual((ws.path/"src/view.ts").read_text(),"export const n=1;\n")
            self.assertEqual(ws.verify().status,"WORKSPACE_INTACT")
            self.assertFalse(ws.verify().release_authorized)
        self.assert_empty()

    def test_unapproved_files_and_git_absent(self):
        with self.workspace() as ws:
            self.assertEqual(sorted(str(p.relative_to(ws.path)) for p in ws.path.rglob("*")),
                             ["src","src/math.py","src/view.ts"])
            for path in (".git",".env","private.txt","test"):
                self.assertFalse((ws.path/path).exists())

    def test_receipt_binds_candidate_snapshot_and_contents(self):
        with self.workspace() as ws:
            receipt=ws.receipt
            self.assertEqual(receipt.commit,self.commit)
            self.assertEqual(receipt.candidate_sha256,self.candidate.sha256)
            self.assertEqual(receipt.snapshot_sha256,self.repo.inspect(self.commit,self.policy).sha256)
            for f in receipt.files:
                content=(ws.path/f.path).read_bytes()
                self.assertEqual(f.size,len(content))
                self.assertEqual(f.sha256,hashlib.sha256(content).hexdigest())
            self.assertEqual(ws.verify().receipt_sha256,receipt.sha256)

    def test_private_permissions(self):
        with self.workspace() as ws:
            self.assertEqual(ws.path.stat().st_mode&0o777,0o700)
            self.assertEqual((ws.path/"src").stat().st_mode&0o777,0o700)
            self.assertEqual((ws.path/"src/math.py").stat().st_mode&0o777,0o600)

    def test_original_repo_remains_unchanged(self):
        self.write("src/math.py","dirty\n")
        before=self.git("status","--porcelain")
        refs=self.git("show-ref")
        index=(self.repo_path/".git/index").read_bytes()
        with self.workspace() as ws:
            self.assertEqual((ws.path/"src/math.py").read_text(),"x=2\n")
        self.assertEqual((self.repo_path/"src/math.py").read_text(),"dirty\n")
        self.assertEqual(self.git("status","--porcelain"),before)
        self.assertEqual(self.git("show-ref"),refs)
        self.assertEqual((self.repo_path/".git/index").read_bytes(),index)

    def test_distinct_workspaces_same_receipt(self):
        with self.workspace() as a,self.workspace() as b:
            self.assertNotEqual(a.path,b.path)
            self.assertEqual(a.receipt,b.receipt)
            self.assertEqual(a.verify(),b.verify())
        self.assert_empty()

    def test_tampered_candidate_rejected_before_creation(self):
        with self.assertRaises(ValueError):
            with self.workspace(replace(self.candidate,manifest=self.candidate.manifest+b" ")):
                self.fail("Invalid candidate materialized")
        self.assert_empty()

    def test_same_size_modified_content_detected_and_cleaned(self):
        with self.assertRaises(WorkspaceError):
            with self.workspace() as ws:
                (ws.path/"src/math.py").write_text("x=9\n")
                self.assertEqual(ws.verify().status,"REVIEW_REQUIRED")
                self.assertNotEqual(ws.verify().status,"WORKSPACE_INTACT")
        self.assert_empty()

    def test_added_file_detected(self):
        with self.assertRaises(WorkspaceError):
            with self.workspace() as ws:
                (ws.path/"extra.py").write_text("pass")
                self.assertEqual(ws.verify().status,"REVIEW_REQUIRED")
        self.assert_empty()

    def test_added_empty_directory_detected(self):
        with self.assertRaises(WorkspaceError):
            with self.workspace() as ws:
                (ws.path/"extra").mkdir()
                self.assertEqual(ws.verify().status,"REVIEW_REQUIRED")
        self.assert_empty()

    def test_removed_file_detected(self):
        with self.assertRaises(WorkspaceError):
            with self.workspace() as ws:
                (ws.path/"src/math.py").unlink()
                self.assertEqual(ws.verify().status,"REVIEW_REQUIRED")
        self.assert_empty()

    def test_symlink_replacement_detected_outside_untouched(self):
        target=self.base/"outside"
        target.write_text("x=2\n")
        with self.assertRaises(WorkspaceError):
            with self.workspace() as ws:
                file=ws.path/"src/math.py"
                file.unlink()
                file.symlink_to(target)
                self.assertEqual(ws.verify().status,"REVIEW_REQUIRED")
        self.assertEqual(target.read_text(),"x=2\n")
        self.assert_empty()

    def test_hardlink_detected_outside_untouched(self):
        target=self.base/"outside"
        target.write_text("x=2\n")
        target.chmod(0o600)
        with self.assertRaises(WorkspaceError):
            with self.workspace() as ws:
                file=ws.path/"src/math.py"
                file.unlink()
                os.link(target,file)
                self.assertEqual(ws.verify().status,"REVIEW_REQUIRED")
        self.assertEqual(target.read_text(),"x=2\n")
        self.assertEqual(target.stat().st_nlink,1)
        self.assert_empty()

    def test_fifo_rejected_without_blocking(self):
        with self.assertRaises(WorkspaceError):
            with self.workspace() as ws:
                file=ws.path/"src/math.py"
                file.unlink()
                os.mkfifo(file,0o600)
                self.assertEqual(ws.verify().status,"REVIEW_REQUIRED")
        self.assert_empty()

    def test_permission_change_detected(self):
        with self.assertRaises(WorkspaceError):
            with self.workspace() as ws:
                (ws.path/"src/math.py").chmod(0o644)
                self.assertEqual(ws.verify().status,"REVIEW_REQUIRED")
        self.assert_empty()

    def test_directory_permission_change_detected(self):
        with self.assertRaises(WorkspaceError):
            with self.workspace() as ws:
                (ws.path/"src").chmod(0o755)
                self.assertEqual(ws.verify().status,"REVIEW_REQUIRED")
        self.assert_empty()

    def test_directory_symlink_detected_without_following(self):
        outside=self.base/"outside-dir"
        outside.mkdir()
        (outside/"math.py").write_text("outside")
        with self.assertRaises(WorkspaceError):
            with self.workspace() as ws:
                import shutil
                shutil.rmtree(ws.path/"src")
                (ws.path/"src").symlink_to(outside,target_is_directory=True)
                self.assertEqual(ws.verify().status,"REVIEW_REQUIRED")
        self.assertEqual((outside/"math.py").read_text(),"outside")
        self.assert_empty()

    def test_replaced_root_manual_cleanup_no_deletion_of_replacement(self):
        outside=self.base/"outside-dir"
        outside.mkdir()
        (outside/"value").write_text("keep")
        workspace=self.workspace()
        with self.assertRaisesRegex(WorkspaceError,"manual cleanup"):
            with workspace as ws:
                original=ws.path
                original.rename(self.parent/"moved")
                original.symlink_to(outside,target_is_directory=True)
                self.assertEqual(ws.verify().status,"REVIEW_REQUIRED")
        self.assertTrue(original.is_symlink())
        self.assertEqual((outside/"value").read_text(),"keep")
        self.assertTrue((self.parent/"moved/src/math.py").exists())

    def test_parent_must_be_private(self):
        self.parent.chmod(0o755)
        with self.assertRaises(WorkspaceError):
            with self.workspace():
                self.fail("Insecure parent accepted")
        self.assert_empty()

    def test_symlink_parent_rejected(self):
        alias=self.base/"alias"
        alias.symlink_to(self.parent,target_is_directory=True)
        with self.assertRaises(OSError):
            with self.workspace(parent=alias):
                self.fail("Symlink parent accepted")
        self.assert_empty()

    def test_parent_inside_checkout_rejected(self):
        inside=self.repo_path/"private-workspaces"
        inside.mkdir(mode=0o700)
        with self.assertRaisesRegex(WorkspaceError,"overlaps"):
            with self.workspace(parent=inside):
                self.fail("Overlapping parent accepted")
        self.assertEqual(list(inside.iterdir()),[])

    def test_parent_inside_git_directory_rejected(self):
        inside=self.repo_path/".git/private-workspaces"
        inside.mkdir(mode=0o700)
        with self.assertRaisesRegex(WorkspaceError,"overlaps"):
            with self.workspace(parent=inside):
                self.fail("Git directory parent accepted")

    def test_linked_worktree_common_git_directory_rejected(self):
        linked=self.base/"linked"
        self.git("worktree","add","--detach",str(linked),self.commit)
        repo=Repository(linked)
        inside=self.repo_path/".git/private-workspaces"
        inside.mkdir(mode=0o700)
        with self.assertRaisesRegex(WorkspaceError,"overlaps"):
            with CandidateWorkspace(repo,self.commit,self.policy,self.candidate,inside):
                self.fail("Shared Git metadata parent accepted")
        self.assertEqual(list(inside.iterdir()),[])

    def test_cleanup_even_if_final_verification_raises(self):
        with self.assertRaisesRegex(RuntimeError,"scan failed"):
            with self.workspace() as ws:
                with patch.object(ws,"verify",side_effect=RuntimeError("scan failed")):
                    ws.close()
        self.assert_empty()

    def test_cleanup_on_body_exception(self):
        with self.assertRaisesRegex(RuntimeError,"body failure"):
            with self.workspace():
                raise RuntimeError("body failure")
        self.assert_empty()

    def test_partial_materialization_failure_cleaned(self):
        with patch("bountyops_workspace._write_file",side_effect=OSError("disk failure")):
            with self.assertRaises(OSError):
                with self.workspace():
                    self.fail("Partial workspace accepted")
        self.assert_empty()

    def test_first_written_file_cleaned_on_second_failure(self):
        from bountyops_workspace import _write_file
        calls=[]
        def fail_second(fd,path,data):
            calls.append(path)
            if len(calls)==2:
                raise OSError("second write failed")
            _write_file(fd,path,data)
        with patch("bountyops_workspace._write_file",side_effect=fail_second):
            with self.assertRaises(OSError):
                with self.workspace():
                    self.fail("Partial workspace accepted")
        self.assertEqual(len(calls),2)
        self.assert_empty()

    def test_workspace_is_single_use(self):
        workspace=self.workspace()
        with workspace:
            pass
        with self.assertRaises(WorkspaceError):
            with workspace:
                self.fail("Workspace reused")
        with self.assertRaises(WorkspaceError):
            workspace.verify()
        self.assert_empty()

    def test_explicit_close_inside_context(self):
        with self.workspace() as ws:
            self.assertEqual(ws.close().status,"WORKSPACE_INTACT")
            self.assert_empty()

    def test_no_candidate_code_execution(self):
        marker=self.base/"marker"
        snapshot=self.repo.inspect(self.commit,self.policy)
        artifact=self.repo.create(self.commit,self.policy,canonical({"schema":1,"changes":[
            {"path":"src/math.py","before_sha256":snapshot.files[0].sha256,
             "replacement":f"import os\nos.system('touch {marker}')\n"}]}))
        with self.workspace(artifact) as ws:
            self.assertIn("os.system",(ws.path/"src/math.py").read_text())
            self.assertFalse(marker.exists())
        self.assertFalse(marker.exists())


if __name__=="__main__":
    unittest.main()
