import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import Mock

from bountyops_gate import (Stage, build_result, command_stage, dotenv_paths, fingerprint,
                            gate_plan, kernel_result, run_gate)


def save(path, data):
    path.write_text(json.dumps(data))


class GateTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.root = self.base / 'repo'
        self.root.mkdir()
        self.git('init', '-q')
        (self.root / 'source.py').write_text('original')
        (self.root / '.gitignore').write_text('ignored.txt\n')
        self.git('add', '.')
        self.git('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid', 'commit', '-qm', 'fixture')
        self.head = self.git('rev-parse', 'HEAD')
        self.output = self.base / 'gates' / 'test'

    def git(self, *args):
        return subprocess.check_output(['git', *args], cwd=self.root, text=True).strip()

    def stage(self, name='test', status='PASS', code=0, success='PASS', *, head=None, action=None, missing=False):
        path = self.output / name / 'result.json'
        def run():
            if action:
                action()
            if not missing:
                path.parent.mkdir()
                save(path, {'status': status, 'commit': self.head if head is None else head})
            return code
        return Stage(name, path, Mock(side_effect=run), success)

    def gate(self, stages, safe=True):
        code = run_gate(self.root, self.output, stages, save, safe)
        return code, json.loads((self.output / 'gate.json').read_text())

    def test_all_pass(self):
        code, data = self.gate([self.stage('a'), self.stage('b')])
        self.assertEqual((code, data['status']), (0, 'CHECKS_PASSED'))
        self.assertTrue(data['source_unchanged'])
        self.assertFalse(data['release_authorized'])
        self.assertEqual(len(data['stages'][0]['report_sha256']), 64)

    def test_failure_does_not_skip_other_checks(self):
        later = self.stage('later')
        code, data = self.gate([self.stage('bad', 'FAIL', 1), later])
        self.assertEqual((code, data['status']), (1, 'NOT_VERIFIED'))
        later.run.assert_called_once()

    def test_mutation_survivor_requires_review(self):
        code, data = self.gate([self.stage('mutation', 'GAPS_FOUND', 1, 'ALL_KILLED')])
        self.assertEqual((code, data['stages'][0]['status']), (1, 'REVIEW_REQUIRED'))

    def test_advisories_block(self):
        code, data = self.gate([self.stage('audit', 'FINDINGS', 1, 'AUDIT_CLEAN')])
        self.assertEqual((code, data['stages'][0]['status']), (1, 'BLOCKED'))

    def test_missing_report_is_not_pass(self):
        code, data = self.gate([self.stage(missing=True)])
        self.assertEqual((code, data['stages'][0]['status']), (1, 'NOT_VERIFIED'))

    def test_wrong_commit_is_not_pass(self):
        code, data = self.gate([self.stage(head='wrong')])
        self.assertEqual((code, data['stages'][0]['status']), (1, 'NOT_VERIFIED'))

    def test_nonzero_with_pass_report_is_not_pass(self):
        code, data = self.gate([self.stage(code=1)])
        self.assertEqual((code, data['stages'][0]['status']), (1, 'NOT_VERIFIED'))

    def test_zero_with_failed_report_is_not_pass(self):
        code, data = self.gate([self.stage(status='FAIL')])
        self.assertEqual((code, data['stages'][0]['status']), (1, 'NOT_VERIFIED'))

    def test_interruption_stops(self):
        later = self.stage('later')
        code, data = self.gate([self.stage('stop', 'INTERRUPTED', 1), later])
        self.assertEqual((code, data['status']), (1, 'INTERRUPTED'))
        later.run.assert_not_called()

    def test_source_change_invalidates_pass(self):
        code, data = self.gate([self.stage(action=lambda: (self.root / 'source.py').write_text('changed'))])
        self.assertEqual((code, data['status']), (1, 'NOT_VERIFIED'))
        self.assertFalse(data['source_unchanged'])
        self.assertEqual(data['changed_paths'], ['source.py'])

    def test_untracked_and_index_changes(self):
        a = fingerprint(self.root)
        (self.root / 'new.py').write_text('new')
        b = fingerprint(self.root)
        self.assertNotEqual(a['tree_sha256'], b['tree_sha256'])
        self.git('add', 'new.py')
        c = fingerprint(self.root)
        self.assertEqual(b['tree_sha256'], c['tree_sha256'])
        self.assertNotEqual(b['index_sha256'], c['index_sha256'])

    def test_ignored_file_not_fingerprinted(self):
        a = fingerprint(self.root)
        (self.root / 'ignored.txt').write_text('ignored')
        self.assertEqual(a, fingerprint(self.root))

    def test_symlink_blocks(self):
        (self.root / 'link').symlink_to(self.root / 'source.py')
        with self.assertRaises(ValueError):
            fingerprint(self.root)

    def test_preflight_unsafe_services(self):
        stage = self.stage()
        code, data = self.gate([stage], safe=False)
        self.assertEqual(code, 1)
        self.assertIn('local test', data['reason'])
        stage.run.assert_not_called()

    def test_dotenv_guard(self):
        frontend = self.root / 'frontend'
        frontend.mkdir()
        (frontend / '.env.example').write_text('example')
        self.assertEqual(dotenv_paths(self.root), [])
        (frontend / '.env.production.local').write_text('fixture')
        stage = self.stage()
        code, data = self.gate([stage])
        self.assertEqual(code, 1)
        self.assertIn('dotenv', data['reason'])
        stage.run.assert_not_called()

    def test_empty_plan_rejected(self):
        with self.assertRaises(ValueError):
            self.gate([])

    def test_plan_has_all_required_stages(self):
        plan = gate_plan(self.root, self.output, {}, Mock(), save, self.git, Mock(), 600, True)
        self.assertEqual([s.name for s in plan], ['kernel', 'baseline', 'frontend-build',
            'discovery-20261211', 'discovery-42', 'race-4', 'race-8', 'faults',
            'mutation-20261211', 'mutation-42', 'npm-audit'])
        self.assertEqual(plan[-1].success, 'AUDIT_CLEAN')
        self.assertEqual(plan[-2].success, 'ALL_KILLED')

    def test_changed_stage_evidence_invalidates_pass(self):
        first = self.stage('first')
        second = self.stage('second', action=lambda: save(first.report, {'status': 'PASS', 'commit': self.head, 'extra': True}))
        code, data = self.gate([first, second])
        self.assertEqual((code, data['status']), (1, 'NOT_VERIFIED'))
        self.assertFalse(data['evidence_unchanged'])
        self.assertTrue(data['stages'][0]['evidence_changed_or_missing'])

    def test_evidence_inside_repo_blocked(self):
        self.output = self.root / 'reports' / 'gate'
        with self.assertRaises(ValueError):
            self.gate([self.stage()])

    def test_kernel_summary(self):
        log = self.base / 'log'
        log.write_text('Ran 195 tests in 1.5s\n\nOK\n')
        self.assertEqual(kernel_result(log), {'tests': 195})
        for text in ('Ran 0 tests in 0.0s\nOK\n', 'Ran 195 tests in 1.5s\nOK (skipped=1)\n', 'OK\n'):
            log.write_text(text)
            with self.assertRaises(ValueError):
                kernel_result(log)

    def test_fresh_build_artifacts(self):
        dist = self.base / 'dist'
        dist.mkdir()
        (dist / 'index.html').write_text('<html></html>')
        with self.assertRaises(ValueError):
            build_result(dist)
        (dist / 'app.js').write_text('console.log(1)')
        self.assertEqual(build_result(dist)['javascript_assets'], 1)

    def test_build_report_isolated_and_fingerprinted(self):
        frontend = self.root / 'frontend'
        frontend.mkdir()
        tracked = frontend / 'bundle-report.html'
        tracked.write_text('existing report')
        self.git('add', 'frontend/bundle-report.html')
        self.git('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid', 'commit', '-qm', 'report')
        before = fingerprint(self.root)
        def execute(name, argv, cwd, log, timeout, env):
            self.assertEqual(cwd, frontend)
            self.assertNotIn('SUPABASE_DB_URL', env)
            self.assertNotIn('REDIS_URL', env)
            report = Path(env['BOUNTYOPS_BUNDLE_REPORT'])
            self.assertEqual(report, self.output / 'build' / 'bundle-report.html')
            dist = Path(argv[argv.index('--outDir') + 1])
            dist.mkdir()
            (dist / 'index.html').write_text('<html></html>')
            (dist / 'app.js').write_text('console.log(1)')
            report.write_text('new report')
            log.write_text('build succeeded')
            return {'status': 'PASS', 'exit_code': 0}
        env = {'SUPABASE_DB_URL': 'fixture', 'REDIS_URL': 'fixture',
               'BOUNTYOPS_BUNDLE_REPORT': str(tracked)}
        plan = gate_plan(self.root, self.output, env, execute, save, self.git, Mock(), 600, True)
        self.assertEqual(plan[2].run(), 0)
        self.assertEqual(fingerprint(self.root), before)
        self.assertEqual(tracked.read_text(), 'existing report')
        result = json.loads(plan[2].report.read_text())
        self.assertEqual(result['validation']['bundle_report'], str(self.output / 'build' / 'bundle-report.html'))
        self.assertEqual(len(result['validation']['bundle_report_sha256']), 64)
        self.assertEqual(env['BOUNTYOPS_BUNDLE_REPORT'], str(tracked))

    def test_missing_empty_or_symlink_bundle_report_rejected(self):
        dist = self.base / 'dist'
        dist.mkdir()
        (dist / 'index.html').write_text('<html></html>')
        (dist / 'app.js').write_text('console.log(1)')
        report = self.base / 'bundle-report.html'
        with self.assertRaises(ValueError):
            build_result(dist, report)
        report.touch()
        with self.assertRaises(ValueError):
            build_result(dist, report)
        report.unlink()
        report.symlink_to(dist / 'index.html')
        with self.assertRaises(ValueError):
            build_result(dist, report)

    def test_command_exit_zero_without_evidence_fails(self):
        def execute(name, argv, cwd, log, timeout, env):
            log.write_text('not a test summary')
            return {'status': 'PASS', 'exit_code': 0}
        code = command_stage(self.root, self.output, 'kernel', [], self.root, 1, {}, execute, save, self.git, kernel_result)
        self.assertEqual(code, 1)
        self.assertEqual(json.loads((self.output / 'result.json').read_text())['status'], 'NOT_VERIFIED')


if __name__ == '__main__':
    unittest.main()
