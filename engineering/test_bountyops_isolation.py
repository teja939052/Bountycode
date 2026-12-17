import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from bountyops_isolation import (isolation_plan, vitest_evidence, native_evidence,
                                  isolated_command, classify, isolate)


class IsolationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.frontend = self.root / 'frontend'
        (self.frontend / 'src').mkdir(parents=True)
        self.name = 'src/example.test.ts'
        (self.frontend / self.name).write_text("import {test} from 'vitest';")
        self.native = 'src/native.test.mjs'
        (self.frontend / self.native).write_text("import test from 'node:test';")
        self.output = self.root / 'report.json'
        self.run = self.root / 'run'
        self.run.mkdir()
        self.data = {'id': 'source', 'commit': 'abc', 'dirty': True, 'status': 'NOT_VERIFIED',
                     'steps': [{'name': 'frontend-tests', 'status': 'FAIL'},
                               {'name': 'frontend-node-001', 'status': 'FAIL', 'test_file': self.native}]}
        (self.run / 'frontend-tests.log').write_text(' ❯ src/example.test.ts (1 test | 1 failed)\n × failure\n')

    def report(self, statuses=('passed',), success=True, name=None):
        self.output.write_text(json.dumps({'success': success, 'testResults': [{'name': str(self.frontend / (name or self.name)),
            'status': 'passed' if success else 'failed', 'assertionResults': [{'status': s, 'title': 'case', 'failureMessages': ['expected 1']} for s in statuses]}]}))
        return vitest_evidence(self.output, self.frontend, self.name)

    def test_valid_report(self):
        self.assertTrue(self.report()['successful'])

    def test_failure_details(self):
        result = self.report(('failed',), False)
        self.assertEqual(result['failures'][0]['messages'], ['expected 1'])
        self.assertFalse(result['successful'])

    def test_empty_report(self):
        self.assertFalse(self.report(())['successful'])

    def test_wrong_file(self):
        self.assertFalse(self.report(name='src/other.test.ts')['complete'])

    def test_missing_report(self):
        self.assertFalse(vitest_evidence(self.output, self.frontend, self.name)['complete'])

    def test_skipped_not_pass(self):
        self.assertFalse(self.report(('passed', 'pending'))['successful'])

    def test_native_failure(self):
        e = native_evidence('not ok 1 - catalog\n  ---\n  error: missing\n  ...\n# tests 1\n# pass 0\n# fail 1\n# cancelled 0\n# skipped 0\n# todo 0\n', self.native)
        self.assertEqual(e['failures'][0]['test'], 'catalog')
        self.assertIn('missing', e['failures'][0]['messages'][0])

    def test_worker_crash(self):
        self.assertEqual(classify({'status': 'FAIL'}, {}, 'Worker exited unexpectedly'), 'WORKER_CRASH')

    def test_incomplete(self):
        self.assertEqual(classify({'status': 'PASS'}, {}, ''), 'INCOMPLETE')

    def test_plan(self):
        self.assertEqual(isolation_plan(self.root, self.data, self.run), [('vitest', self.name), ('node', self.native)])
        self.assertEqual(len(isolation_plan(self.root, self.data, self.run, True)), 2)

    def test_missing_suite_blocks(self):
        (self.frontend / self.native).unlink()
        with self.assertRaises(ValueError):
            isolation_plan(self.root, self.data, self.run)

    def test_commands(self):
        self.assertEqual(isolated_command('node', self.native, self.output)[-1], self.native)
        command = isolated_command('vitest', self.name, self.output)
        self.assertEqual(command, [
            'node', './node_modules/vitest/vitest.mjs', 'run',
            '--maxWorkers=1', '--pool=forks', '--reporter=json',
            '--outputFile', str(self.output), self.name
        ])

    def test_isolation_preserves_original(self):
        original = self.run / 'report.json'
        original.write_text(json.dumps(self.data))
        before = original.read_bytes()
        def execute(label, argv, cwd, log, timeout, env):
            log.write_text('Worker exited unexpectedly')
            return {'status': 'FAIL', 'seconds': 0}
        def save(path, value):
            path.write_text(json.dumps(value))
        output = self.run / 'isolation-test'
        result = isolate(self.root, self.data, self.run, output, 1, {}, execute, save,
                         lambda *args: 'abc' if args[0] == 'rev-parse' else '')
        self.assertEqual(result, 1)
        self.assertEqual(original.read_bytes(), before)
        self.assertEqual(json.loads((output / 'isolation.json').read_text())['counts'], {'WORKER_CRASH': 2})


if __name__ == '__main__':
    unittest.main()
