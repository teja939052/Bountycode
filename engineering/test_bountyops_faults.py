import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock
import xml.etree.ElementTree as ET

from bountyops_faults import EXPECTED, SOURCES, TEST, fingerprints, run_faults
from bountyops_discovery import junit_evidence

MODULE = 'test_bountyops_faults_postgres'


def xml_report(path, *, names=EXPECTED, module=MODULE, fail=False, skip=False):
    root = ET.Element('testsuites')
    suite = ET.SubElement(root, 'testsuite')
    for i, name in enumerate(sorted(names)):
        node = ET.SubElement(suite, 'testcase', name=name, classname='tests.' + module)
        if i == 0 and fail:
            ET.SubElement(node, 'failure').text = 'partial durable write'
        if i == 0 and skip:
            ET.SubElement(node, 'skipped')
    path.write_bytes(ET.tostring(root))


class FaultRecoveryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.output = self.root / 'report'
        for name in SOURCES:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('fixture')

    def run_probe(self, *, limit=60, safe=True, fail=False, skip=False, change=False, missing=False, timeout=False, bad_exit=False, interrupted=False):
        def run(name, argv, cwd, log, limit, env):
            self.assertEqual(name, 'postgres-faults')
            self.assertIn(TEST, argv)
            self.assertEqual(cwd, self.root / 'backend')
            log.write_text('fixture')
            if not missing:
                xml_report(Path(argv[-1]), fail=fail, skip=skip)
            if change:
                (self.root / SOURCES[-1]).write_text('changed')
            return {'status': 'INTERRUPTED' if interrupted else 'TIMEOUT' if timeout else 'FAIL' if fail else 'PASS',
                    'exit_code': 1 if fail or bad_exit else 0}
        execute = Mock(side_effect=run)
        git = lambda *args: 'abc' if args[0] == 'rev-parse' else ''
        code = run_faults(self.root, self.output, limit, {}, execute,
                        lambda p, d: p.write_text(json.dumps(d)), git, safe)
        return code, json.loads((self.output / 'faults.json').read_text()), execute.call_count

    def test_pass(self):
        code, data, calls = self.run_probe()
        self.assertEqual((code, data['status'], calls), (0, 'PASS', 1))
        self.assertEqual(data['evidence']['passed'], 5)

    def test_blocked(self):
        code, data, calls = self.run_probe(safe=False)
        self.assertEqual((code, data['status'], calls), (1, 'BLOCKED', 0))

    def test_failure(self):
        code, data, _ = self.run_probe(fail=True)
        self.assertEqual((code, data['outcome']), (1, 'ASSERTION_FAIL'))
        self.assertIn('partial durable write', data['evidence']['failures'][0]['messages'])

    def test_skipped_is_not_pass(self):
        code, data, _ = self.run_probe(skip=True)
        self.assertEqual(code, 1)
        self.assertFalse(data['evidence']['successful'])

    def test_missing_evidence(self):
        code, data, _ = self.run_probe(missing=True)
        self.assertEqual((code, data['outcome']), (1, 'INCOMPLETE'))

    def test_timeout(self):
        code, data, _ = self.run_probe(timeout=True)
        self.assertEqual((code, data['outcome']), (1, 'TIMEOUT'))

    def test_inconsistent_exit(self):
        code, data, _ = self.run_probe(bad_exit=True)
        self.assertEqual((code, data['outcome']), (1, 'INCOMPLETE'))

    def test_interrupted(self):
        code, data, _ = self.run_probe(interrupted=True)
        self.assertEqual((code, data['status']), (1, 'INTERRUPTED'))

    def test_changed_source(self):
        code, data, _ = self.run_probe(change=True)
        self.assertEqual(code, 1)
        self.assertFalse(data['source_unchanged'])

    def test_invalid_timeout(self):
        with self.assertRaises(ValueError):
            self.run_probe(limit=601)
        self.assertFalse(self.output.exists())

    def test_symlink_source(self):
        p = self.root / SOURCES[0]
        p.unlink()
        p.symlink_to(self.root / SOURCES[-1])
        with self.assertRaises(ValueError):
            fingerprints(self.root)

    def test_wrong_module_or_missing_scenario(self):
        path = self.root / 'wrong.xml'
        xml_report(path, module='other')
        self.assertFalse(junit_evidence(path, EXPECTED, MODULE)['complete'])
        xml_report(path, names={next(iter(EXPECTED))})
        self.assertFalse(junit_evidence(path, EXPECTED, MODULE)['complete'])
