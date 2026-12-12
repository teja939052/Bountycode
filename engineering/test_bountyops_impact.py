import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from bountyops_impact import analyze, snapshot, js_targets, py_targets, graph, reachable, chain, safe_path


class ImpactTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.git('init', '-q')
        self.git('config', 'user.email', 'test@example.invalid')
        self.git('config', 'user.name', 'Test')
        self.write('frontend/src/auth.ts', 'export const auth = 1;')
        self.write('frontend/src/client.ts', 'import {auth} from "./auth";')
        self.write('frontend/src/client.test.ts', 'import "./client";')
        self.write('frontend/src/other.test.ts', 'import "./other";')
        self.write('backend/app/services/payments.py', 'x = 1\n')
        self.write('backend/app/routes.py', 'from app.services import payments\n')
        self.write('backend/tests/test_routes.py', 'from app import routes\n')
        self.write('.gitignore', 'ignored.txt\n')
        self.git('add', '.')
        self.git('commit', '-qm', 'base')

    def git(self, *args):
        return subprocess.check_output(['git', *args], cwd=self.root).decode().strip()

    def write(self, name, value):
        p = self.root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(value)

    def test_frontend_transitive(self):
        self.write('frontend/src/auth.ts', 'export const auth = 2;')
        result = analyze(self.root)
        self.assertEqual(result['priority_tests'], [{'path': 'frontend/src/client.test.ts', 'chain': ['frontend/src/auth.ts', 'frontend/src/client.ts', 'frontend/src/client.test.ts']}])
        self.assertIn('security-auth', result['risk_domains'])
        self.assertTrue(result['full_verification_required'])
        self.assertEqual(result['status'], 'PLAN_ONLY')

    def test_backend_transitive(self):
        self.write('backend/app/services/payments.py', 'x = 2\n')
        result = analyze(self.root)
        self.assertEqual(result['priority_tests'][0]['path'], 'backend/tests/test_routes.py')
        self.assertIn('payments', result['risk_domains'])

    def test_staged_unstaged_untracked_ignored(self):
        self.write('frontend/src/auth.ts', 'changed')
        self.git('add', 'frontend/src/auth.ts')
        self.write('frontend/src/client.ts', 'changed')
        self.write('new file.txt', 'new')
        self.write('ignored.txt', 'ignored')
        result = snapshot(self.root, 'HEAD')
        self.assertEqual({c['path'] for c in result['changes']}, {'frontend/src/auth.ts', 'frontend/src/client.ts', 'new file.txt'})
        self.assertTrue(all(len(c['sha256']) == 64 for c in result['changes']))

    def test_committed_and_local(self):
        base = self.git('rev-parse', 'HEAD')
        self.write('frontend/src/auth.ts', 'changed')
        self.git('commit', '-qam', 'next')
        self.write('frontend/src/client.ts', 'local')
        self.assertEqual(len(snapshot(self.root, base)['changes']), 2)

    def test_deleted_dependency(self):
        (self.root / 'frontend/src/auth.ts').unlink()
        result = analyze(self.root)
        self.assertEqual(result['changes'][0]['state'], 'absent')
        self.assertEqual(result['priority_tests'][0]['path'], 'frontend/src/client.test.ts')

    def test_alias_and_js_extension(self):
        universe = {'frontend/src/a.ts', 'frontend/src/b/index.ts'}
        self.assertEqual(js_targets('frontend/src/test.ts', 'import x from "@/a.js"; import("./b")', universe), universe)

    def test_python_relative(self):
        universe = {'backend/app/services/__init__.py', 'backend/app/services/payments.py'}
        self.assertEqual(py_targets('backend/app/routes.py', 'from .services import payments', universe), universe)

    def test_cycle(self):
        parents = reachable({'a': {'b'}, 'b': {'a', 'c'}}, {'a'})
        self.assertEqual(chain(parents, 'c'), ['a', 'b', 'c'])

    def test_symlink_and_traversal(self):
        (self.root / 'link').symlink_to('/etc/passwd')
        with self.assertRaises(ValueError):
            safe_path(self.root, 'link')
        with self.assertRaises(ValueError):
            safe_path(self.root, '../outside')
        self.assertEqual(snapshot(self.root, 'HEAD')['changes'][0]['state'], 'unsupported')

    def test_invalid_ref(self):
        with self.assertRaises(ValueError):
            snapshot(self.root, '--help')

    def test_parse_failure_and_non_source(self):
        self.write('backend/app/routes.py', 'invalid syntax !!!')
        self.write('frontend/package.json', '{}')
        result = analyze(self.root)
        self.assertTrue(result['scan_issues'])
        self.assertIn('frontend/package.json', result['non_source_changes'])
        self.assertIn('build-release', result['risk_domains'])
        self.assertTrue(result['full_verification_required'])

    def test_stale_plan(self):
        real = snapshot(self.root, 'HEAD')
        changed = {**real, 'head': 'different'}
        with patch('bountyops_impact.snapshot', side_effect=[real, changed]):
            self.assertEqual(analyze(self.root)['status'], 'STALE')

    def test_empty_plan_not_release(self):
        result = analyze(self.root)
        self.assertEqual(result['changes'], [])
        self.assertTrue(result['full_verification_required'])
