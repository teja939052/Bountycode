"""Offline release-controller contracts; no provider or database writes."""
import copy
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx
import bountyops_ship as s

OLD = "1" * 40
NEW = "2" * 40
BEFORE = {"render": {"id": "dep-old", "commit": OLD},
          "frontend": {"id": "pages-old", "commit": OLD},
          "staging": {"id": "stage-old", "commit": OLD}}
AFTER = {"render": {"id": "dep-new", "commit": NEW},
         "frontend": {"id": "pages-new", "commit": NEW},
         "staging": {"id": "stage-new", "commit": NEW}}


class MemoryJournal:
    def __init__(self, data=None):
        self.data = data or {"events": []}
        self.path = Path("/private/controller/operations.json")

    def record(self, phase, **fields):
        self.data.update(fields)
        self.data.setdefault("events", []).append({"phase": phase})
        self.data["phase"] = phase


class FakeProviders:
    def __init__(self, state):
        self.state = copy.deepcopy(state)
        self.writes = []
        self.client = object()

    def snapshot(self):
        return copy.deepcopy(self.state)

    def upload(self, package, name, branch, commit):
        self.writes.append(("upload", name, branch, commit))
        key = "frontend" if name == "bountycode" else "staging"
        self.state[key] = copy.deepcopy(AFTER[key])

    def render(self, method="GET", suffix="", data=None):
        if method == "GET":
            return {"id": "dep-old", "status": "deactivated", "commit": {"id": OLD}}
        self.writes.append(("render", suffix, data))
        if suffix == "/rollback":
            return {"id": "dep-restored", "commit": {"id": OLD}}
        return {"id": "dep-new", "commit": {"id": NEW}}

    def wait_render(self, deploy, commit):
        self.state["render"] = {"id": deploy, "commit": commit}

    def pages(self, name, method="GET", suffix="", data=None):
        if method == "GET":
            return {"id": "pages-old", "environment": "production",
                    "latest_stage": {"status": "success"},
                    "deployment_trigger": {"metadata": {"commit_hash": OLD}}}
        self.writes.append(("pages", name, suffix))
        self.state["frontend"] = copy.deepcopy(BEFORE["frontend"])


class ProviderContracts(unittest.TestCase):
    def test_disabled_preview_policy_allowed(self):
        s.require_pages_policy({"production_deployments_enabled": False,
                                "preview_deployment_setting": "none"})

    def test_exact_compiler_preview_allowed(self):
        s.require_pages_policy({"production_deployments_enabled": False,
                                "preview_deployment_setting": "custom",
                                "preview_branch_includes": ["release/bountyforge-integration"],
                                "preview_branch_excludes": []})

    def test_unapproved_preview_policies_block(self):
        for mode, includes, excludes in (
            ("all", [], []),
            ("custom", ["*"], []),
            ("custom", ["main"], []),
            ("custom", ["release/*"], []),
            ("custom", ["release/bountyforge-integration", "other"], []),
            ("custom", ["release/bountyforge-integration"], ["main"]),
            ("custom", [], []),
        ):
            with self.subTest(mode=mode, includes=includes, excludes=excludes):
                with self.assertRaises(ValueError):
                    s.require_pages_policy({"production_deployments_enabled": False,
                                            "preview_deployment_setting": mode,
                                            "preview_branch_includes": includes,
                                            "preview_branch_excludes": excludes})

    def test_auto_production_always_blocks(self):
        for value in (True, None, "false"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                s.require_pages_policy({"production_deployments_enabled": value,
                                        "preview_deployment_setting": "none"})

    def test_misaligned_release_reported(self):
        current = copy.deepcopy(BEFORE)
        current["frontend"] = copy.deepcopy(AFTER["frontend"])
        self.assertFalse(s.release_alignment(current))
        self.assertTrue(s.release_alignment(BEFORE))
        provider = FakeProviders(current)
        journal = MemoryJournal()
        with patch.object(s, "git", return_value=NEW), \
             patch.object(s, "verify_gate", return_value="hash"):
            with self.assertRaisesRegex(ValueError, "reconcile"):
                s.ship(Path("/repo"), Path("/evidence"), provider, journal)
        self.assertEqual(provider.writes, [])

    def test_single_live_render(self):
        self.assertEqual(s.render_live([{"deploy": {
            "id": "dep-old", "status": "live", "commit": {"id": OLD}}}]), BEFORE["render"])

    def test_render_active_deployment_blocks(self):
        for status in s.ACTIVE:
            with self.subTest(status=status), self.assertRaises(ValueError):
                s.render_live([{"deploy": {"status": status}}])

    def test_no_live_render_blocks(self):
        with self.assertRaises(ValueError):
            s.render_live([])

    def test_pages_preview_rejected(self):
        with self.assertRaises(ValueError):
            s.cf_live({"name": "bountycode", "production_branch": "main",
                       "canonical_deployment": {"environment": "preview"}}, "bountycode")

    def test_external_production_change_blocks(self):
        with self.assertRaises(ValueError):
            s.unchanged_production(BEFORE, AFTER)

    def test_smoke_correct_content_type_and_auth(self):
        def respond(request):
            path = request.url.path
            if path == "/api/v1/auth/me":
                return httpx.Response(401, json={"detail": "not authenticated"})
            if path.startswith("/api/"):
                return httpx.Response(200, json={"status": "ok"})
            return httpx.Response(200, text="html", headers={"content-type": "text/html"})
        with httpx.Client(transport=httpx.MockTransport(respond)) as client:
            self.assertEqual(len(s.smoke(client, s.SITE)), 5)

    def test_html_error_not_accepted_as_health(self):
        with httpx.Client(transport=httpx.MockTransport(
                lambda request: httpx.Response(200, text="html",
                                               headers={"content-type": "text/html"}))) as client:
            with self.assertRaises(ValueError):
                s.smoke(client, s.API, False)


class ReleaseContracts(unittest.TestCase):
    def execute(self, fail_at=None):
        provider = FakeProviders(BEFORE)
        journal = MemoryJournal()
        main = [OLD]
        def git(root, *args):
            if args[0] == "rev-parse":
                return NEW
            if args[0] == "push":
                main[0] = NEW
            return ""
        def gate(*args):
            if fail_at == "gate":
                raise ValueError("stale gate")
            return "local-hash"
        def smoke(client, base, frontend=True):
            if fail_at == base:
                raise ValueError("smoke failed")
            return [{"pass": True}]
        with patch.object(s, "git", side_effect=git), \
             patch.object(s, "remote_main", side_effect=lambda root: main[0]), \
             patch.object(s, "verify_gate", side_effect=gate), \
             patch.object(s, "production_build", return_value=(Path("/package"), "dist", "func")), \
             patch.object(s, "verify_package"), patch.object(s, "approve"), \
             patch("builtins.input", return_value="public"), \
             patch.object(s, "smoke", side_effect=smoke):
            if fail_at:
                with self.assertRaises(ValueError):
                    s.ship(Path("/repo"), Path("/evidence"), provider, journal)
            else:
                s.ship(Path("/repo"), Path("/evidence"), provider, journal)
        return provider, journal, main[0]

    def test_ordered_release(self):
        p, j, main = self.execute()
        self.assertEqual(main, NEW)
        self.assertEqual(j.data["phase"], "RELEASE_SMOKE_PASSED")
        self.assertEqual(j.data["authenticated_journeys"], "NOT_VERIFIED")
        self.assertEqual([w[:2] for w in p.writes],
                         [("upload", "bountycode-staging"), ("render", "/deploys"),
                          ("upload", "bountycode")])
        self.assertEqual(p.writes[1][2]["commitId"], NEW)

    def test_stale_gate_no_provider_mutation(self):
        p, _, main = self.execute("gate")
        self.assertEqual(p.writes, [])
        self.assertEqual(main, OLD)

    def test_staging_smoke_failure_blocks_production(self):
        p, _, main = self.execute(s.STAGING)
        self.assertEqual(len(p.writes), 1)
        self.assertEqual(main, OLD)

    def test_backend_smoke_failure_blocks_frontend(self):
        p, j, main = self.execute(s.API)
        self.assertEqual(len(p.writes), 2)
        self.assertEqual(j.data["new_backend"], AFTER["render"])
        self.assertEqual(main, NEW)

    def test_production_smoke_failure_keeps_recovery_identity(self):
        p, j, _ = self.execute(s.SITE)
        self.assertEqual(len(p.writes), 3)
        self.assertEqual(j.data["new_frontend"], AFTER["frontend"])


class RecoveryContracts(unittest.TestCase):
    def setUp(self):
        self.data = {"commit": NEW, "previous": copy.deepcopy(BEFORE),
                     "new_backend": copy.deepcopy(AFTER["render"]),
                     "new_frontend": copy.deepcopy(AFTER["frontend"]),
                     "database_migration": False, "frontend_intent": True,
                     "events": [{"phase": "BACKEND_INTENT"}]}

    def test_recovery_targets_known_live_deployments(self):
        s.recovery_guard(self.data, AFTER)

    def test_unknown_deployment_blocks(self):
        current = copy.deepcopy(AFTER)
        current["render"]["id"] = "dep-unrelated"
        with self.assertRaises(ValueError):
            s.recovery_guard(self.data, current)

    def test_migration_blocks(self):
        self.data["database_migration"] = True
        with self.assertRaises(ValueError):
            s.recovery_guard(self.data, AFTER)

    def test_ambiguous_frontend_blocks(self):
        self.data.pop("new_frontend")
        with self.assertRaises(ValueError):
            s.recovery_guard(self.data, {**AFTER, "frontend": BEFORE["frontend"]})

    def test_ambiguous_backend_blocks(self):
        self.data.pop("new_backend")
        with self.assertRaises(ValueError):
            s.recovery_guard(self.data, BEFORE)

    def test_repeat_recovery_blocks(self):
        self.data["recovery_started"] = True
        with self.assertRaises(ValueError):
            s.recovery_guard(self.data, AFTER)

    def test_recovery_order_and_postchecks(self):
        p = FakeProviders(AFTER)
        j = MemoryJournal(self.data)
        with patch.object(s, "approve"), patch.object(s, "smoke", return_value=[{"pass": True}]):
            s.recover(p, j)
        self.assertEqual([w[:2] for w in p.writes],
                         [("pages", "bountycode"), ("render", "/rollback")])
        self.assertEqual(j.data["phase"], "RECOVERY_SMOKE_PASSED")
        self.assertEqual(j.data["recovered"]["render"]["commit"], OLD)
        self.assertEqual(j.data["recovered"]["frontend"], BEFORE["frontend"])


if __name__ == "__main__":
    unittest.main()
