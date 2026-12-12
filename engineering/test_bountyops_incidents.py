import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

from bountyops_incidents import (FRONT_TEST, FRONT_SOURCES, BACK_SOURCES, RACE_TEST,
                                 build_ledger, correlate, run_incidents, triage)
from bountyops_concurrency import EXPECTED, SOURCES

COMMIT = 'a' * 40
CASE = 'BountyOps generated redirect properties keeps generated inputs local and idempotent'
OTHER = 'other case'


class IncidentTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / 'repo'
        self.home = Path(tmp.name) / 'history'
        for p in FRONT_SOURCES | BACK_SOURCES | set(SOURCES):
            path = self.root / p
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('original')

    def hashes(self, paths):
        return {p: hashlib.sha256((self.root / p).read_bytes()).hexdigest() for p in paths}

    def discovery(self, second, *, seed=42, cases=8, fail=True, unstable=False, name=CASE, suffix='12345678'):
        run = self.home / 'discovery' / f'20261211T1200{second:02}Z-{suffix}'
        run.mkdir(parents=True)
        statuses = {name: 'failed' if fail else 'passed', OTHER: 'passed', 'third': 'passed', 'fourth': 'passed', 'fifth': 'passed'}
        raw = {'success': not fail, 'testResults': [{'name': str(self.root / FRONT_TEST),
                'status': 'failed' if fail else 'passed', 'assertionResults': [
                    {'fullName': n, 'status': s, 'failureMessages': ['private synthetic message']} for n,s in statuses.items()]}]}
        (run / 'frontend.json').write_text(json.dumps(raw))
        xml = ET.Element('testsuites')
        for i in range(cases):
            ET.SubElement(xml, 'testcase', classname='tests.test_bountyops_discovery', name=f'test_generated_evidence_sequence[{i}]')
        (run / 'backend.xml').write_bytes(ET.tostring(xml))
        report = {'schema': 1, 'status': 'NOT_VERIFIED' if fail or unstable else 'PASS', 'commit': COMMIT,
                  'seed': seed, 'cases_per_generator': cases, 'source_unchanged': not unstable,
                  'source_hashes': self.hashes(FRONT_SOURCES | BACK_SOURCES), 'results': [
                    {'name': 'frontend-properties', 'outcome': 'ASSERTION_FAIL' if fail else 'PASS',
                     'execution': {'status': 'FAIL' if fail else 'PASS', 'exit_code': 1 if fail else 0}, 'evidence': {'complete': True, 'successful': not fail,
                        'assertions': 5, 'passed': 4 if fail else 5, 'failures': [{'test': name, 'messages': ['private synthetic message']}] if fail else []}},
                    {'name': 'backend-properties', 'outcome': 'PASS', 'execution': {'status': 'PASS', 'exit_code': 0},
                     'evidence': {'complete': True, 'successful': True, 'assertions': cases, 'passed': cases, 'failures': []}}]}
        (run / 'discovery.json').write_text(json.dumps(report))
        return run

    def race(self, second, *, workers=4, fail=True, skipped=False):
        run = self.home / 'races' / f'20261211T1200{second:02}Z-12345678'
        run.mkdir(parents=True)
        xml = ET.Element('testsuites')
        first = sorted(EXPECTED)[0]
        for n in sorted(EXPECTED):
            node = ET.SubElement(xml, 'testcase', classname='tests.test_bountyops_concurrency_postgres', name=n)
            if n == first and fail:
                ET.SubElement(node, 'skipped' if skipped else 'failure').text = 'synthetic'
        (run / 'race.xml').write_bytes(ET.tostring(xml))
        data = {'schema': 1, 'status': 'NOT_VERIFIED' if fail else 'PASS', 'commit': COMMIT, 'workers': workers,
                'source_unchanged': True, 'source_hashes': self.hashes(set(SOURCES)), 'outcome': 'ASSERTION_FAIL' if fail else 'PASS',
                'execution': {'status': 'FAIL' if fail else 'PASS', 'exit_code': 1 if fail else 0}, 'evidence': {'complete': True, 'successful': not fail,
                'assertions': 2, 'passed': 1 if fail else 2, 'failures': [{'test': first, 'messages': ['synthetic']}] if fail else []}}
        (run / 'race.json').write_text(json.dumps(data))
        return run

    def ledger(self):
        return build_ledger(self.root, self.home, lambda c: c == COMMIT)

    def configs(self):
        return self.ledger()['incidents'][0]['configurations']

    def test_open_and_triage(self):
        self.discovery(1)
        data = self.ledger()
        item = data['incidents'][0]
        self.assertEqual(item['triage']['domain'], 'security-auth')
        self.assertEqual(item['configurations'][0]['status'], 'OPEN')
        self.assertNotIn('private synthetic message', json.dumps(data))
        self.assertEqual(item['configurations'][0]['reproduce'], ['bountyops','discover','--seed','42','--cases','8'])

    def test_retest_changed_source(self):
        self.discovery(1)
        (self.root / 'frontend/src/utils/returnTo.ts').write_text('repair')
        self.discovery(2, fail=False)
        cfg = self.configs()[0]
        self.assertEqual(cfg['status'], 'RETEST_PASSED_CHANGED_SOURCES')
        self.assertEqual(cfg['changed_selected_sources'], ['frontend/src/utils/returnTo.ts'])
        self.assertTrue(cfg['current_selected_sources_match_retest'])
        (self.root / 'frontend/src/utils/returnTo.ts').write_text('new edit')
        self.assertFalse(self.configs()[0]['current_selected_sources_match_retest'])

    def test_same_source_retest_not_fix(self):
        self.discovery(1)
        self.discovery(2, fail=False)
        self.assertEqual(self.configs()[0]['status'], 'RETEST_PASSED_SAME_SOURCES')

    def test_multiple_seeds_grouped_but_not_interchangeable(self):
        self.discovery(1, seed=42)
        self.discovery(2, seed=7)
        self.discovery(3, seed=42, fail=False)
        self.assertEqual({c['config']['seed']: c['status'] for c in self.configs()}, {42:'RETEST_PASSED_SAME_SOURCES',7:'OPEN'})

    def test_changed_test_cannot_close(self):
        self.discovery(1)
        (self.root / FRONT_TEST).write_text('weakened test')
        self.discovery(2, fail=False)
        self.assertEqual(self.configs()[0]['status'], 'OPEN')

    def test_changed_case_count_cannot_close(self):
        self.discovery(1)
        self.discovery(2, fail=False, cases=16)
        self.assertEqual(self.configs()[0]['status'], 'OPEN')

    def test_missing_test_identity_cannot_close(self):
        self.discovery(1)
        self.discovery(2, fail=False, name='replacement')
        self.assertEqual(self.configs()[0]['status'], 'OPEN')

    def test_same_second_cannot_close(self):
        self.discovery(1)
        self.discovery(1, fail=False, suffix='ffffffff')
        self.assertEqual(self.configs()[0]['status'], 'OPEN')

    def test_reopened_after_failure(self):
        self.discovery(1)
        self.discovery(2, fail=False)
        self.discovery(3)
        cfg = self.configs()[0]
        self.assertEqual(cfg['status'], 'OPEN')
        self.assertEqual(cfg['failure_count'], 2)

    def test_unstable_and_tampered_summary_rejected(self):
        self.discovery(1, unstable=True)
        run = self.discovery(2)
        report = json.loads((run / 'discovery.json').read_text())
        report['results'][0]['evidence']['failures'][0]['test'] = 'different case'
        (run / 'discovery.json').write_text(json.dumps(report))
        data = self.ledger()
        self.assertEqual(data['incidents'], [])
        self.assertEqual(len(data['issues']), 3)

    def test_wrong_commit_and_symlink_rejected(self):
        run = self.discovery(1)
        alias = run.parent / '20261211T120002Z-12345678'
        alias.symlink_to(run, target_is_directory=True)
        data = build_ledger(self.root, self.home, lambda _: False)
        self.assertEqual(data['incidents'], [])
        self.assertEqual(len(data['issues']), 2)

    def test_race_workers_must_match(self):
        self.race(1, workers=4)
        self.race(2, workers=8, fail=False)
        self.assertEqual(self.configs()[0]['status'], 'OPEN')
        self.race(3, workers=4, fail=False)
        self.assertEqual(self.configs()[0]['status'], 'RETEST_PASSED_SAME_SOURCES')

    def test_skips_are_not_defects(self):
        self.race(1, skipped=True)
        data = self.ledger()
        self.assertEqual(data['incidents'], [])
        self.assertEqual(len(data['issues']), 1)

    def test_persistent_ledger_and_original_evidence_unchanged(self):
        run = self.discovery(1)
        original = (run / 'discovery.json').read_bytes()
        with patch('bountyops_incidents.subprocess.run') as proc:
            proc.return_value.returncode = 0
            self.assertEqual(run_incidents(self.root, self.home), 0)
        self.assertEqual((run / 'discovery.json').read_bytes(), original)
        self.assertEqual(json.loads((self.home / 'incidents/ledger.json').read_text())['status'], 'HISTORY_ONLY')

    def test_later_changed_test_requires_retest(self):
        self.discovery(1)
        self.discovery(2, fail=False)
        (self.root / FRONT_TEST).write_text('changed test')
        self.discovery(3, fail=False)
        self.assertEqual(self.configs()[0]['status'], 'RETEST_REQUIRED')
