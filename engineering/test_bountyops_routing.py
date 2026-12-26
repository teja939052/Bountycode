import json
import os
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import bountyops
from pathlib import Path
from bountyops_routing import inventory, frontend_steps, native_summary, vitest_summary


class RoutingTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.frontend = self.root / 'frontend'
        (self.frontend / 'src').mkdir(parents=True)
        self.write('src/ui.test.tsx', "import {it} from 'vitest';")

    def write(self, path, source):
        p = self.frontend / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(source)

    def test_split_and_proxy(self):
        self.write('src/labs.test.mjs', "import test from 'node:test';")
        self.write('scripts/pages-proxy.test.mjs', "import {test} from 'node:test';")
        plan = inventory(self.root)
        self.assertEqual(plan['node'], ['src/labs.test.mjs', 'scripts/pages-proxy.test.mjs'])
        self.assertEqual(plan['vitest'], ['src/ui.test.tsx'])
        steps = frontend_steps(plan, self.frontend, 300)
        self.assertEqual(len(steps), 3)
        self.assertEqual(steps[0][1][-1], 'src/labs.test.mjs')
        self.assertEqual(steps[1][1][-1], 'scripts/pages-proxy.test.mjs')
        self.assertEqual(steps[-1][1][-2:], ['--exclude', 'src/labs.test.mjs'])
        self.assertIn('--pool=forks', steps[-1][1])
        self.assertEqual(steps[-1][1][:3], ['node','./node_modules/vitest/vitest.mjs','run'])
        self.assertNotIn('scripts/pages-proxy.test.mjs', steps[-1][1])

    def test_composite_npm_script_cannot_redirect_vitest(self):
        self.write('package.json', json.dumps({'scripts': {
            'test': 'npm run test:unit && npm run test:node',
            'test:unit': 'vitest run',
            'test:node': 'node --test'
        }}))
        steps = frontend_steps(inventory(self.root), self.frontend, 300)
        self.assertEqual(steps[-1][1], [
            'node', './node_modules/vitest/vitest.mjs', 'run',
            '--maxWorkers=1', '--pool=forks'
        ])

    def test_unknown_stays_in_vitest(self):
        self.write('src/unknown.spec.js', 'describe("global",()=>{})')
        self.assertIn('src/unknown.spec.js', inventory(self.root)['vitest'])

    def test_mixed_blocks(self):
        self.write('src/mixed.test.mjs', "import test from 'node:test';import {it} from 'vitest';")
        plan = inventory(self.root)
        self.assertTrue(plan['blocked'])
        self.assertFalse(frontend_steps(plan, self.frontend, 300)[0][-1])

    def test_unsupported_native_ts_blocks(self):
        self.write('src/native.test.ts', "import test from 'node:test';")
        self.assertTrue(inventory(self.root)['blocked'])

    def test_symlink_blocks(self):
        (self.frontend / 'src/link.test.js').symlink_to(self.frontend / 'src/ui.test.tsx')
        self.assertTrue(inventory(self.root)['blocked'])

    def test_empty_blocks(self):
        (self.frontend / 'src/ui.test.tsx').unlink()
        self.assertTrue(inventory(self.root)['blocked'])

    def test_vitest_expected_count(self):
        good = ' Test Files  2 passed (2)\n Tests  7 passed (7)\n'
        self.assertTrue(vitest_summary(good, 2))
        self.assertFalse(vitest_summary(good, 3))
        self.assertFalse(vitest_summary('Worker exited unexpectedly', 2))

    def test_skipped_or_todo_is_not_certified(self):
        for key in ("skipped", "todo"):
            counts = dict(tests=2, pass_=1, fail=0, cancelled=0, skipped=0, todo=0)
            counts[key] = 1
            raw = "\n".join(f"# {k.rstrip('_')} {v}" for k, v in counts.items())
            self.assertFalse(native_summary(raw)["successful"])
        for summary in ("1 passed | 1 skipped (2)", "1 passed | 1 todo (2)", "1 passed (2)"):
            self.assertFalse(vitest_summary(" Test Files  1 passed (1)\n Tests  " + summary + "\n", 1))

    def test_native_incomplete_and_failure(self):
        self.assertFalse(native_summary('# tests 1\n# pass 1')['successful'])
        self.assertFalse(native_summary('# tests 1\n# pass 0\n# fail 1\n# cancelled 0\n# skipped 0\n# todo 0')['successful'])

    def test_frontend_only_runs_native_and_vitest_and_rejects_invalid_audit(self):
        self.write('src/native.test.mjs', "import test from 'node:test';")
        reports = self.root / 'reports'
        called = []

        def fake_execute(name, argv, cwd, log, timeout, env):
            called.append(name)
            raw = ''
            if name.startswith('frontend-node-'):
                raw = '# Subtest: real\n# tests 1\n# pass 1\n# fail 0\n# cancelled 0\n# skipped 0\n# todo 0\n'
            elif name == 'frontend-tests':
                raw = ' Test Files  1 passed (1)\n Tests  1 passed (1)\n'
            elif name == 'npm-production-audit':
                raw = json.dumps({'metadata': {'vulnerabilities': {'total': 0}}, 'vulnerabilities': {}})
            log.write_text(raw)
            return {'name': name, 'status': 'PASS', 'exit_code': 0, 'log': str(log)}

        old_umask = os.umask(0o077)
        try:
            with patch.object(bountyops, 'ROOT', self.root), patch.object(bountyops, 'REPORTS', reports), patch.object(bountyops, 'git', return_value='abc'), patch.object(bountyops, 'execute', side_effect=fake_execute), patch('builtins.print'):
                self.assertEqual(bountyops.verify(audit=True, frontend_only=True), 1)
        finally:
            os.umask(old_umask)
        report = json.loads(next(reports.glob('*/report.json')).read_text())
        self.assertEqual(called, ['frontend-typecheck', 'frontend-node-001', 'frontend-tests', 'npm-audit', 'npm-production-audit'])
        self.assertEqual(report['scope'], 'frontend-only')
        self.assertEqual([step['status'] for step in report['steps']], ['PASS', 'PASS', 'PASS', 'FAIL', 'PASS'])
        self.assertEqual(report['status'], 'NOT_VERIFIED')

    @unittest.skipUnless(shutil.which('node'), 'Node unavailable')
    def test_real_node_pass_fail_and_empty(self):
        for name, body, expected in [('pass', "test('real',()=>{});", True), ('fail', "test('real',()=>{throw Error('failure')});", False), ('empty', '', False)]:
            path = f'src/{name}.test.mjs'
            self.write(path, "import test from 'node:test';\n" + body)
            result = subprocess.run(['node','--test','--test-concurrency=1','--test-reporter=tap',path], cwd=self.frontend, capture_output=True, text=True, timeout=15)
            self.assertEqual(native_summary(result.stdout, path)['successful'], expected, result.stdout)


if __name__ == '__main__':
    unittest.main()
