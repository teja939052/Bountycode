import json
from pathlib import Path
import tempfile
import unittest
from bountyops_diagnostics import frontend_findings, audit_findings, diagnose_run, read_log, source_runner


class DiagnosticsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / 'frontend/src').mkdir(parents=True)
        (self.root / 'frontend/src/node.test.mjs').write_text("import test from 'node:test';")
        (self.root / 'frontend/src/proxy.test.js').write_text("import {it} from 'vitest';")

    def test_worker_and_runner_mismatch(self):
        log = ''' ❯ src/node.test.mjs (0 test)
 ❯ src/proxy.test.js (0 test)
 ❯ src/button.test.tsx (7 tests | 3 failed) 12ms
     ✓ renders children 3ms
     × applies primary variant 12ms
     × applies secondary variant 4ms
     × applies danger variant 3ms
Error: Worker exited unexpectedly'''
        f = frontend_findings(log, self.root)
        self.assertTrue(f['worker_crash'])
        self.assertFalse(f['complete_summary'])
        self.assertEqual(f['observed_failed_assertions'], 3)
        self.assertEqual(f['node_runner_mismatches'], ['src/node.test.mjs'])
        self.assertEqual(f['unresolved_zero_suites'], ['src/proxy.test.js'])
        self.assertEqual(f['failed_suites'][0]['failed_cases'][0], 'applies primary variant')

    def test_ansi_and_duplicate_suite(self):
        f = frontend_findings('\x1b[31m ❯ src/a.test.ts (1 test | 1 failed)\x1b[0m\n ❯ src/a.test.ts (1 test | 1 failed)\n Test Files 1 failed', self.root)
        self.assertEqual(f['observed_failed_assertions'], 1)
        self.assertTrue(f['complete_summary'])

    def test_deliberate_exception_not_worker_crash(self):
        f = frontend_findings('Error: Test error\n Test Files 1 passed', self.root)
        self.assertFalse(f['worker_crash'])
        self.assertEqual(f['observed_failed_assertions'], 0)

    def test_mixed_and_outside(self):
        (self.root / 'frontend/src/mixed.test.js').write_text("import test from 'node:test'; import {it} from 'vitest';")
        self.assertEqual(source_runner(self.root, 'src/mixed.test.js'), 'mixed')
        self.assertEqual(source_runner(self.root, '../secret'), 'unknown')

    def test_audit_major(self):
        f = audit_findings(json.dumps({'metadata': {'vulnerabilities': {'total': 2, 'high': 1, 'critical': 1}}, 'vulnerabilities': {'router': {'severity': 'high', 'isDirect': False, 'fixAvailable': True}, 'orval': {'severity': 'critical', 'isDirect': True, 'fixAvailable': {'name': 'orval', 'version': '8.52.0', 'isSemVerMajor': True}}}}))
        self.assertEqual(f['counts']['total'], 2)
        self.assertEqual(f['packages'][1]['fix'], 'major-review')
        self.assertEqual(f['packages'][0]['fix'], 'candidate')

    def test_bad_audit(self):
        for raw in ('not json', '{}', '{"error":{}}', '[]', '{"metadata":{"vulnerabilities":{"total":1}},"vulnerabilities":{}}'):
            self.assertEqual(audit_findings(raw)['kind'], 'audit-unreadable')

    def test_clean_audit(self):
        self.assertEqual(audit_findings('{"metadata":{"vulnerabilities":{"total":0}},"vulnerabilities":{}}')['counts']['total'], 0)

    def test_missing_and_timeout(self):
        d = diagnose_run({'id':'run','commit':'abc','dirty':True,'status':'NOT_VERIFIED','steps':[{'name':'frontend-tests','status':'FAIL'},{'name':'npm-audit','status':'TIMEOUT'}]}, self.root, self.root)
        self.assertEqual([f['kind'] for f in d['findings']], ['evidence-unavailable','execution-incomplete'])
        self.assertEqual(d['verification_status'], 'NOT_VERIFIED')

    def test_log_path_guard(self):
        with self.assertRaises(ValueError):
            read_log(self.root, {'name':'../secret'})
        (self.root / 'frontend-tests.log').symlink_to(self.root / 'frontend/src/node.test.mjs')
        with self.assertRaises(ValueError):
            read_log(self.root, {'name':'frontend-tests'})


if __name__ == '__main__':
    unittest.main()
