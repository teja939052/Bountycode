import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from dataclasses import replace
from unittest.mock import patch

from bountyops_authority import canonical
from bountyops_check_catalog import TrustedCheckCatalog
from bountyops_repository import FilePolicy, Repository
from bountyops_repo_verify import RepositoryStaticVerifier, MAX_AGE, _lex_check
from bountyops_workspace import CandidateWorkspace, WorkspaceError

KEY = b"v" * 32


class StaticRepositoryVerificationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.repo_path = self.base / "repo"
        self.repo_path.mkdir()
        self.parent = self.base / "workspaces"
        self.parent.mkdir(mode=0o700)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Fixture")
        self.git("config", "user.email", "fixture@example.invalid")
        self.write("src/math.py", "def twice(x):\n    return x * 2\n")
        self.write("src/view.ts", "export const n: number = 1;\n")
        self.write("src/app.js", "export const value = {n: 1};\n")
        self.write("src/style.css", ".box { color: red; }\n")
        self.git("add", ".")
        self.git("commit", "-qm", "base")
        self.commit = self.git("rev-parse", "HEAD").strip()
        self.repo = Repository(self.repo_path)
        self.policy = FilePolicy(("src/app.js", "src/math.py", "src/style.css", "src/view.ts"))
        self.verifier = RepositoryStaticVerifier(KEY)

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.repo_path), *args], check=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              text=True).stdout

    def write(self, path, content):
        target = self.repo_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content)

    def candidate(self, changes=None):
        changes = changes or {"src/math.py": "def twice(x):\n    return 2 * x\n"}
        snapshot = self.repo.inspect(self.commit, self.policy)
        files = {item.path: item for item in snapshot.files}
        draft = canonical({"schema": 1, "changes": [
            {"path": path, "before_sha256": files[path].sha256, "replacement": content}
            for path, content in sorted(changes.items())]})
        return self.repo.create(self.commit, self.policy, draft)

    def workspace(self, candidate):
        return CandidateWorkspace(self.repo, self.commit, self.policy, candidate, self.parent)

    def test_valid_candidate_static_accepted_not_release_authorized(self):
        candidate = self.candidate()
        with self.workspace(candidate) as workspace:
            bundle = self.verifier.verify(workspace, candidate, issued_at=100)
            self.assertEqual(bundle.status, "STATIC_ACCEPTED")
            self.assertFalse(bundle.release_authorized)
            self.assertEqual(self.verifier.evaluate(workspace, candidate, bundle, now=100),
                             "STATIC_ACCEPTED")

    def test_report_binds_all_files_and_checkers(self):
        candidate = self.candidate()
        with self.workspace(candidate) as workspace:
            bundle = self.verifier.verify(workspace, candidate, issued_at=100)
            report = json.loads(bundle.report)
            self.assertEqual([(item["path"], item["checker"]) for item in report["checks"]],
                             [("src/app.js", "ecma-lex"), ("src/math.py", "python-ast"),
                              ("src/style.css", "css-lex"), ("src/view.ts", "ecma-lex")])
            self.assertEqual(report["candidate_sha256"], candidate.sha256)
            self.assertEqual(report["commit"], self.commit)
            self.assertEqual(report["receipt_sha256"], workspace.receipt.sha256)
            self.assertEqual(report["catalog_sha256"], TrustedCheckCatalog().sha256)
            self.assertEqual(report["scope"], "static_syntax_and_workspace_integrity_only")

    def test_catalog_manifest_is_complete_and_candidate_bound(self):
        candidate = self.candidate()
        with self.workspace(candidate) as workspace:
            bundle = self.verifier.verify(workspace, candidate, issued_at=100)
            self.assertEqual(bundle.manifest["required_checks"],
                             list(TrustedCheckCatalog().check_ids))
            self.assertEqual(bundle.manifest["candidate_sha256"], candidate.sha256)
            self.assertEqual(bundle.manifest["commit"], self.commit)
            self.assertEqual(bundle.manifest["receipt_sha256"], workspace.receipt.sha256)

    def test_behavioral_checks_explicitly_unavailable_and_release_blocked(self):
        candidate = self.candidate()
        with self.workspace(candidate) as workspace:
            bundle = self.verifier.verify(workspace, candidate, issued_at=100)
            report = json.loads(bundle.report)
            behavioral = [x for x in report["catalog_results"]
                          if x["check_id"].startswith("behavior.")]
            self.assertEqual({x["status"] for x in behavioral}, {"UNSUPPORTED"})
            self.assertEqual(bundle.status, "STATIC_ACCEPTED")
            self.assertEqual(bundle.evidence.status, "BLOCKED")
            self.assertFalse(bundle.release_authorized)

    def test_tampered_catalog_manifest_blocks_static_evaluation(self):
        candidate = self.candidate()
        with self.workspace(candidate) as workspace:
            bundle = self.verifier.verify(workspace, candidate, issued_at=100)
            manifest = dict(bundle.manifest, candidate_sha256="0" * 64)
            altered = replace(bundle, manifest=manifest)
            self.assertEqual(self.verifier.evaluate(workspace, candidate, altered, now=100),
                             "BLOCKED")

    def test_tampered_catalog_evidence_blocks_static_evaluation(self):
        candidate = self.candidate()
        with self.workspace(candidate) as workspace:
            bundle = self.verifier.verify(workspace, candidate, issued_at=100)
            evidence = replace(bundle.evidence, mac="0" * 64)
            altered = replace(bundle, evidence=evidence)
            self.assertEqual(self.verifier.evaluate(workspace, candidate, altered, now=100),
                             "BLOCKED")

    def test_different_catalog_policy_blocks_static_evaluation(self):
        candidate = self.candidate()
        with self.workspace(candidate) as workspace:
            bundle = self.verifier.verify(workspace, candidate, issued_at=100)
            other = TrustedCheckCatalog(tuple(
                x for x in [TrustedCheckCatalog().definition(i)
                            for i in TrustedCheckCatalog().check_ids]
                if x.check_id != "static.css.lex"
            ))
            self.assertEqual(RepositoryStaticVerifier(KEY, other).evaluate(
                workspace, candidate, bundle, now=100), "BLOCKED")

    def test_python_syntax_error_blocks(self):
        candidate = self.candidate({"src/math.py": "def twice(:\n    pass\n"})
        with self.workspace(candidate) as workspace:
            bundle = self.verifier.verify(workspace, candidate)
            self.assertEqual(bundle.status, "BLOCKED")
            report = json.loads(bundle.report)
            failed = next(item for item in report["checks"] if item["path"] == "src/math.py")
            self.assertEqual(failed["status"], "FAIL")

    def test_javascript_unbalanced_delimiter_blocks(self):
        candidate = self.candidate({"src/app.js": "export const value = ({n: 1};\n"})
        with self.workspace(candidate) as workspace:
            self.assertEqual(self.verifier.verify(workspace, candidate).status, "BLOCKED")

    def test_typescript_unterminated_string_blocks(self):
        candidate = self.candidate({"src/view.ts": "export const n = 'broken\n"})
        with self.workspace(candidate) as workspace:
            self.assertEqual(self.verifier.verify(workspace, candidate).status, "BLOCKED")

    def test_css_unterminated_comment_blocks(self):
        candidate = self.candidate({"src/style.css": ".box { /* broken\n"})
        with self.workspace(candidate) as workspace:
            self.assertEqual(self.verifier.verify(workspace, candidate).status, "BLOCKED")

    def test_delimiters_inside_strings_and_comments_ignored(self):
        _lex_check("const x = ')'; // (]\nconst y = {a: 1};")
        _lex_check(".x { content: '}'; /* { [ ( */ color: red; }", css=True)

    def test_candidate_python_never_executes(self):
        marker = self.base / "executed"
        source = f"from pathlib import Path\nPath({str(marker)!r}).write_text('bad')\n"
        candidate = self.candidate({"src/math.py": source})
        with self.workspace(candidate) as workspace:
            bundle = self.verifier.verify(workspace, candidate)
            self.assertEqual(bundle.status, "STATIC_ACCEPTED")
            self.assertFalse(marker.exists())
        self.assertFalse(marker.exists())

    def test_candidate_javascript_never_executes(self):
        marker = self.base / "executed-js"
        source = f"require('fs').writeFileSync({str(marker)!r}, 'bad');\n"
        candidate = self.candidate({"src/app.js": source})
        with self.workspace(candidate) as workspace:
            self.assertEqual(self.verifier.verify(workspace, candidate).status,
                             "STATIC_ACCEPTED")
            self.assertFalse(marker.exists())

    def test_workspace_tampering_before_verify_blocks(self):
        candidate = self.candidate()
        with self.assertRaises(WorkspaceError):
            with self.workspace(candidate) as workspace:
                (workspace.path / "src/math.py").write_text("x = 9\n")
                self.assertEqual(self.verifier.verify(workspace, candidate).status, "BLOCKED")

    def test_workspace_change_during_read_blocks(self):
        candidate = self.candidate()
        with self.workspace(candidate) as workspace:
            original = workspace.read_verified
            calls = 0
            def change(path):
                nonlocal calls
                content = original(path)
                calls += 1
                if calls == 1:
                    (workspace.path / "src/math.py").write_text("x = 9\n")
                return content
            with patch.object(workspace, "read_verified", side_effect=change):
                self.assertEqual(self.verifier.verify(workspace, candidate).status, "BLOCKED")
            (workspace.path / "src/math.py").write_text("def twice(x):\n    return 2 * x\n")

    def test_foreign_candidate_blocks(self):
        candidate = self.candidate()
        other = self.candidate({"src/math.py": "def twice(x): return x+x\n"})
        with self.workspace(candidate) as workspace:
            self.assertEqual(self.verifier.verify(workspace, other).status, "BLOCKED")

    def test_report_tampering_blocks(self):
        candidate = self.candidate()
        with self.workspace(candidate) as workspace:
            bundle = self.verifier.verify(workspace, candidate, issued_at=100)
            changed = replace(bundle, report=bundle.report + b" ")
            self.assertEqual(self.verifier.evaluate(workspace, candidate, changed, now=100),
                             "BLOCKED")

    def test_mac_tampering_blocks(self):
        candidate = self.candidate()
        with self.workspace(candidate) as workspace:
            bundle = self.verifier.verify(workspace, candidate, issued_at=100)
            self.assertEqual(self.verifier.evaluate(
                workspace, candidate, replace(bundle, mac="0" * 64), now=100), "BLOCKED")

    def test_status_tampering_blocks(self):
        candidate = self.candidate()
        with self.workspace(candidate) as workspace:
            bundle = self.verifier.verify(workspace, candidate, issued_at=100)
            self.assertEqual(self.verifier.evaluate(
                workspace, candidate, replace(bundle, status="PASS"), now=100), "BLOCKED")

    def test_release_authorized_tampering_blocks(self):
        candidate = self.candidate()
        with self.workspace(candidate) as workspace:
            bundle = self.verifier.verify(workspace, candidate, issued_at=100)
            self.assertEqual(self.verifier.evaluate(
                workspace, candidate, replace(bundle, release_authorized=True), now=100),
                "BLOCKED")

    def test_wrong_key_blocks(self):
        candidate = self.candidate()
        with self.workspace(candidate) as workspace:
            bundle = self.verifier.verify(workspace, candidate, issued_at=100)
            self.assertEqual(RepositoryStaticVerifier(b"x" * 32).evaluate(
                workspace, candidate, bundle, now=100), "BLOCKED")

    def test_expired_and_future_evidence_blocked(self):
        candidate = self.candidate()
        with self.workspace(candidate) as workspace:
            bundle = self.verifier.verify(workspace, candidate, issued_at=100)
            self.assertEqual(self.verifier.evaluate(
                workspace, candidate, bundle, now=100 + MAX_AGE), "STATIC_ACCEPTED")
            self.assertEqual(self.verifier.evaluate(
                workspace, candidate, bundle, now=101 + MAX_AGE), "BLOCKED")
            self.assertEqual(self.verifier.evaluate(workspace, candidate, bundle, now=99),
                             "BLOCKED")

    def test_invalid_issued_at_rejected(self):
        candidate = self.candidate()
        with self.workspace(candidate) as workspace:
            for value in (True, -1, 1.5, "1"):
                with self.subTest(value=value), self.assertRaises(ValueError):
                    self.verifier.verify(workspace, candidate, issued_at=value)

    def test_short_key_rejected(self):
        with self.assertRaises(ValueError):
            RepositoryStaticVerifier(b"short")

    def test_invalid_verification_inputs_rejected(self):
        candidate = self.candidate()
        with self.workspace(candidate) as workspace:
            with self.assertRaises(ValueError):
                self.verifier.verify(None, candidate)
            with self.assertRaises(ValueError):
                self.verifier.verify(workspace, None)

    def test_read_verified_only_receipt_files(self):
        candidate = self.candidate()
        with self.workspace(candidate) as workspace:
            with self.assertRaises(WorkspaceError):
                workspace.read_verified(".env")
            with self.assertRaises(WorkspaceError):
                workspace.read_verified("../src/math.py")

    def test_read_verified_after_close_rejected(self):
        candidate = self.candidate()
        workspace = self.workspace(candidate)
        with workspace:
            self.assertTrue(workspace.read_verified("src/math.py"))
        with self.assertRaises(WorkspaceError):
            workspace.read_verified("src/math.py")

    def test_static_acceptance_does_not_change_repository(self):
        candidate = self.candidate()
        status = self.git("status", "--porcelain")
        refs = self.git("show-ref")
        index = (self.repo_path / ".git/index").read_bytes()
        with self.workspace(candidate) as workspace:
            self.assertEqual(self.verifier.verify(workspace, candidate).status,
                             "STATIC_ACCEPTED")
        self.assertEqual(self.git("status", "--porcelain"), status)
        self.assertEqual(self.git("show-ref"), refs)
        self.assertEqual((self.repo_path / ".git/index").read_bytes(), index)

    def test_signed_failure_remains_blocked(self):
        candidate = self.candidate({"src/math.py": "def broken(: pass\n"})
        with self.workspace(candidate) as workspace:
            bundle = self.verifier.verify(workspace, candidate, issued_at=100)
            self.assertEqual(bundle.status, "BLOCKED")
            self.assertEqual(self.verifier.evaluate(workspace, candidate, bundle, now=100),
                             "BLOCKED")


if __name__ == "__main__":
    unittest.main()
