import json
from dataclasses import replace
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from bountyops_behavior import BehavioralBundle, BehavioralVerificationBoundary, MAX_AGE
from bountyops_check_catalog import CheckDefinition, TrustedCheckCatalog
from bountyops_repository import FilePolicy, Repository
from bountyops_sandbox import CandidateSandbox, SandboxResult
from bountyops_workspace import CandidateWorkspace

KEY = b"b" * 32


class BehavioralBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.repo_path = self.root / "repo"
        self.repo_path.mkdir()
        subprocess.run(["git", "init", "-q", str(self.repo_path)], check=True)
        subprocess.run(["git", "-C", str(self.repo_path), "config", "user.email", "test@example.invalid"], check=True)
        subprocess.run(["git", "-C", str(self.repo_path), "config", "user.name", "Test"], check=True)
        (self.repo_path / "app.py").write_text("print('old')\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(self.repo_path), "add", "app.py"], check=True)
        subprocess.run(["git", "-C", str(self.repo_path), "commit", "-qm", "base"], check=True)
        self.repo = Repository(self.repo_path)
        self.commit = subprocess.check_output(["git", "-C", str(self.repo_path), "rev-parse", "HEAD"], text=True).strip()
        self.policy = FilePolicy(("app.py",))
        self.snapshot = self.repo.inspect(self.commit, self.policy)
        old = self.snapshot.files[0].sha256
        from bountyops_authority import canonical
        draft = canonical({"schema": 1, "changes": [{"path": "app.py", "before_sha256": old,
                           "replacement": "print('new')\n"}]})
        self.candidate = self.repo.create(self.commit, self.policy, draft)
        self.workspaces = self.root / "workspaces"
        self.workspaces.mkdir(mode=0o700)

    def tearDown(self):
        self.temp.cleanup()

    def workspace(self):
        return CandidateWorkspace(self.repo, self.commit, self.policy, self.candidate, self.workspaces)

    def boundary(self, *, catalog=None, sandbox=None):
        return BehavioralVerificationBoundary(KEY, catalog=catalog, sandbox=sandbox)

    def test_default_catalog_behavior_is_explicitly_unsupported(self):
        boundary = self.boundary()
        with self.workspace() as workspace:
            bundle = boundary.verify(workspace, self.candidate, issued_at=100)
            report = boundary.inspect(workspace, self.candidate, bundle, now=100)
            self.assertEqual(bundle.status, "BLOCKED")
            self.assertFalse(bundle.release_authorized)
            self.assertEqual([x["status"] for x in report["results"]], ["UNSUPPORTED", "UNSUPPORTED"])
            self.assertEqual(boundary.evaluate(workspace, self.candidate, bundle, now=100), "BLOCKED")

    def test_disabled_catalog_never_probes_or_executes(self):
        sandbox = CandidateSandbox(enabled=True)
        boundary = self.boundary(sandbox=sandbox)
        with self.workspace() as workspace, patch.object(sandbox, "probe") as probe, patch.object(sandbox, "run") as run:
            # Capability is currently sampled once at the boundary even though
            # disabled adapters cannot pass; execution must still never occur.
            probe.return_value = SandboxResult("ISOLATION_PROBE_PASSED")
            bundle = boundary.verify(workspace, self.candidate, issued_at=100)
            self.assertEqual(bundle.status, "BLOCKED")
            probe.assert_not_called()
            run.assert_not_called()

    def enabled_catalog(self):
        base = TrustedCheckCatalog()
        checks = []
        for check_id in base.check_ids:
            d = base.definition(check_id)
            checks.append(CheckDefinition(d.check_id, d.version, d.adapter, d.scope,
                                          True if d.scope == "behavioral" else d.enabled))
        return TrustedCheckCatalog(checks)

    def test_live_probe_is_not_behavioral_acceptance(self):
        sandbox = CandidateSandbox(enabled=True)
        boundary = self.boundary(catalog=self.enabled_catalog(), sandbox=sandbox)
        with self.workspace() as workspace, \
                patch.object(sandbox, "probe", return_value=SandboxResult("ISOLATION_PROBE_PASSED")), \
                patch.object(sandbox, "run") as run:
            bundle = boundary.verify(workspace, self.candidate, issued_at=100)
            report = boundary.inspect(workspace, self.candidate, bundle, now=100)
            self.assertEqual([x["status"] for x in report["results"]], ["BLOCKED", "BLOCKED"])
            self.assertEqual(report["sandbox_capability"], "ISOLATION_PROBE_PASSED")
            run.assert_not_called()

    def test_unavailable_isolation_blocks_without_execution(self):
        sandbox = CandidateSandbox(enabled=True)
        boundary = self.boundary(catalog=self.enabled_catalog(), sandbox=sandbox)
        for capability in (SandboxResult("UNAVAILABLE"), SandboxResult("BLOCKED"), SandboxResult("TIMED_OUT")):
            with self.subTest(capability=capability.status), self.workspace() as workspace, \
                    patch.object(sandbox, "probe", return_value=capability), \
                    patch.object(sandbox, "run") as run:
                bundle = boundary.verify(workspace, self.candidate, issued_at=100)
                report = boundary.inspect(workspace, self.candidate, bundle, now=100)
                self.assertTrue(all(x["status"] == "BLOCKED" for x in report["results"]))
                run.assert_not_called()

    def test_probe_exception_fails_closed(self):
        sandbox = CandidateSandbox(enabled=True)
        boundary = self.boundary(catalog=self.enabled_catalog(), sandbox=sandbox)
        with self.workspace() as workspace, patch.object(sandbox, "probe", side_effect=RuntimeError("secret")), patch.object(sandbox, "run") as run:
            bundle = boundary.verify(workspace, self.candidate, issued_at=100)
            report = boundary.inspect(workspace, self.candidate, bundle, now=100)
            self.assertEqual(report["sandbox_capability"], "UNAVAILABLE")
            run.assert_not_called()

    def test_forged_success_is_rejected(self):
        boundary = self.boundary()
        with self.workspace() as workspace:
            bundle = boundary.verify(workspace, self.candidate, issued_at=100)
            report = json.loads(bundle.report)
            report["results"][0]["status"] = "PASS"
            forged = BehavioralBundle(json.dumps(report, sort_keys=True, separators=(",", ":")).encode("ascii"), bundle.mac, "BLOCKED")
            self.assertIsNone(boundary.inspect(workspace, self.candidate, forged, now=100))

    def test_release_authorization_claim_is_rejected(self):
        boundary = self.boundary()
        with self.workspace() as workspace:
            bundle = boundary.verify(workspace, self.candidate, issued_at=100)
            forged = replace(bundle, release_authorized=True)
            self.assertIsNone(boundary.inspect(workspace, self.candidate, forged, now=100))

    def test_wrong_key_rejects_bundle(self):
        boundary = self.boundary()
        other = BehavioralVerificationBoundary(b"z" * 32)
        with self.workspace() as workspace:
            bundle = boundary.verify(workspace, self.candidate, issued_at=100)
            self.assertIsNone(other.inspect(workspace, self.candidate, bundle, now=100))

    def test_stale_and_future_evidence_rejected(self):
        boundary = self.boundary()
        with self.workspace() as workspace:
            bundle = boundary.verify(workspace, self.candidate, issued_at=100)
            self.assertIsNone(boundary.inspect(workspace, self.candidate, bundle, now=100 + MAX_AGE + 1))
            self.assertIsNone(boundary.inspect(workspace, self.candidate, bundle, now=99))

    def test_foreign_candidate_is_rejected(self):
        boundary = self.boundary()
        old = self.snapshot.files[0].sha256
        from bountyops_authority import canonical
        draft = canonical({"schema": 1, "changes": [{"path": "app.py", "before_sha256": old,
                           "replacement": "print('other')\n"}]})
        other_candidate = self.repo.create(self.commit, self.policy, draft)
        with self.workspace() as workspace:
            bundle = boundary.verify(workspace, self.candidate, issued_at=100)
            self.assertIsNone(boundary.inspect(workspace, other_candidate, bundle, now=100))

    def test_foreign_catalog_policy_rejects_bundle(self):
        boundary = self.boundary()
        other = self.boundary(catalog=self.enabled_catalog())
        with self.workspace() as workspace:
            bundle = boundary.verify(workspace, self.candidate, issued_at=100)
            self.assertIsNone(other.inspect(workspace, self.candidate, bundle, now=100))

    def test_invalid_configuration_rejected(self):
        with self.assertRaises(ValueError):
            BehavioralVerificationBoundary(b"short")
        with self.assertRaises(ValueError):
            BehavioralVerificationBoundary(KEY, catalog=object())
        with self.assertRaises(ValueError):
            BehavioralVerificationBoundary(KEY, sandbox=object())

    def test_invalid_inputs_and_time_rejected(self):
        boundary = self.boundary()
        with self.workspace() as workspace:
            with self.assertRaises(ValueError):
                boundary.verify(None, self.candidate)
            with self.assertRaises(ValueError):
                boundary.verify(workspace, None)
            for value in (True, -1, 1.5, "1"):
                with self.assertRaises(ValueError):
                    boundary.verify(workspace, self.candidate, issued_at=value)


if __name__ == "__main__":
    unittest.main()
