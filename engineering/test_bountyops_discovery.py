import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock
import xml.etree.ElementTree as ET

from bountyops_discovery import BACK, FRONT, discover, pytest_evidence, source_hashes


def xml_report(path, cases=8, failure=None, skip=None):
    root = ET.Element('testsuites')
    suite = ET.SubElement(root, 'testsuite')
    for i in range(cases):
        n = ET.SubElement(suite, 'testcase', classname='tests.test_bountyops_discovery',
                          name=f'test_generated_evidence_sequence[{i}]')
        if i == failure:
            ET.SubElement(n, 'failure').text = 'seed=7 case=2'
        if i == skip:
            ET.SubElement(n, 'skipped')
    path.write_bytes(ET.tostring(root))


class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.output = self.root / 'report'
        self.xml = self.root / 'test.xml'
        for name in ('frontend/' + FRONT, 'backend/' + BACK, 'frontend/src/utils/returnTo.ts',
                     'backend/app/services/evidence_aggregate.py',
                     'frontend/src/components/learning/foundation-labs/contracts.ts',
                     'frontend/src/components/learning/foundation-labs/registry.ts'):
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('fixture')

    def test_pytest_complete(self):
        xml_report(self.xml)
        self.assertTrue(pytest_evidence(self.xml, 8)['successful'])

    def test_pytest_failure(self):
        xml_report(self.xml, failure=2)
        evidence = pytest_evidence(self.xml, 8)
        self.assertFalse(evidence['successful'])
        self.assertEqual(evidence['passed'], 7)
        self.assertEqual(evidence['failures'][0]['messages'], ['seed=7 case=2'])

    def test_pytest_skip(self):
        xml_report(self.xml, skip=2)
        self.assertFalse(pytest_evidence(self.xml, 8)['successful'])

    def test_pytest_incomplete(self):
        xml_report(self.xml, cases=7)
        self.assertFalse(pytest_evidence(self.xml, 8)['complete'])

    def test_pytest_wrong_suite(self):
        xml_report(self.xml)
        self.xml.write_text(self.xml.read_text().replace('test_bountyops_discovery', 'test_other'))
        self.assertFalse(pytest_evidence(self.xml, 8)['complete'])

    def test_pytest_reject_entity(self):
        self.xml.write_text('<!DOCTYPE x [<!ENTITY a "test">]><x>&a;</x>')
        self.assertFalse(pytest_evidence(self.xml, 8)['complete'])

    def test_hashes_and_symlink(self):
        before = source_hashes(self.root)
        p = self.root / 'frontend' / FRONT
        p.write_text('new fixture')
        self.assertNotEqual(before, source_hashes(self.root))
        p.unlink()
        p.symlink_to(self.xml)
        with self.assertRaises(ValueError):
            source_hashes(self.root)

    def run_discovery(self, *, backend_safe=True, fail=False, change=False, seed=7):
        def run(name, argv, cwd, log, timeout, env):
            log.write_text('fixture log')
            self.assertEqual(env['BOUNTYOPS_SEED'], str(seed))
            self.assertEqual(env['BOUNTYOPS_CASES'], '8')
            if name == 'frontend-properties':
                self.assertNotIn('SUPABASE_DB_URL', env)
                self.assertNotIn('REDIS_URL', env)
                Path(argv[argv.index('--outputFile') + 1]).write_text(json.dumps({
                    'success': not fail, 'testResults': [{'name': str(cwd / FRONT),
                    'status': 'failed' if fail else 'passed', 'assertionResults': [
                        {'status': 'failed' if fail and i == 0 else 'passed', 'title': f'case-{i}',
                         'failureMessages': ['counterexample']} for i in range(5)]}]}))
            else:
                xml_report(self.output / 'backend.xml')
                if change:
                    (self.root / 'frontend' / FRONT).write_text('changed')
            return {'status': 'FAIL' if fail and name == 'frontend-properties' else 'PASS'}
        def save(path, data):
            path.write_text(json.dumps(data))
        git = lambda *args: 'abc' if args[0] == 'rev-parse' else ''
        execute = Mock(side_effect=run)
        code = discover(self.root, self.output, seed, 8, 10, {'SUPABASE_DB_URL': 'local', 'REDIS_URL': 'local'}, execute, save, git, backend_safe)
        return code, json.loads((self.output / 'discovery.json').read_text()), execute.call_count

    def test_pass(self):
        code, data, count = self.run_discovery()
        self.assertEqual((code, data['status'], count), (0, 'PASS', 2))

    def test_failure_continues(self):
        code, data, count = self.run_discovery(fail=True)
        self.assertEqual((code, data['status'], count), (1, 'NOT_VERIFIED', 2))
        self.assertEqual(data['results'][0]['outcome'], 'ASSERTION_FAIL')
        self.assertEqual(data['results'][1]['outcome'], 'PASS')

    def test_backend_guard(self):
        code, data, count = self.run_discovery(backend_safe=False)
        self.assertEqual((code, data['status'], count), (1, 'NOT_VERIFIED', 1))
        self.assertEqual(data['results'][1]['outcome'], 'BLOCKED')

    def test_source_change_invalidates(self):
        code, data, _ = self.run_discovery(change=True)
        self.assertEqual(code, 1)
        self.assertFalse(data['source_unchanged'])

    def test_invalid_seed(self):
        with self.assertRaises(ValueError):
            self.run_discovery(seed=-1)
        self.assertFalse(self.output.exists())
