import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from bountyops_review import load_isolation, retry_plan

class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.run = Path(self.tmp.name)
        self.name = 'isolation-123456789abc'
        (self.run / self.name).mkdir()
        self.data = {'id': 'source', 'commit': 'abc'}
        self.report = {'schema': 1, 'source_run': 'source', 'source_commit': 'abc',
                       'current_commit': 'abc', 'current_commit_end': 'abc', 'status': 'NOT_VERIFIED',
                       'results': [{'file': 'src/a.test.ts', 'runner': 'vitest', 'outcome': 'PASS', 'evidence': {}},
                                   {'file': 'src/b.test.mjs', 'runner': 'node', 'outcome': 'TIMEOUT', 'evidence': {}}]}
    def load(self):
        (self.run / self.name / 'isolation.json').write_text(json.dumps(self.report))
        return load_isolation(self.run, self.name, self.data)
    def test_load(self):
        self.assertEqual(self.load(), self.report)
    def test_path_traversal(self):
        with self.assertRaises(ValueError):
            load_isolation(self.run, '../outside', self.data)
    def test_wrong_run(self):
        self.report['source_run'] = 'other'
        with self.assertRaises(ValueError): self.load()
    def test_duplicate(self):
        self.report['results'].append(self.report['results'][0])
        with self.assertRaises(ValueError): self.load()
    def test_retry(self):
        with patch('bountyops_review.inventory', return_value={'blocked': [], 'node': ['src/b.test.mjs'], 'vitest': ['src/a.test.ts']}):
            self.assertEqual(retry_plan(self.run, self.load(), 'abc'), [('node', 'src/b.test.mjs')])
    def test_changed_commit(self):
        with self.assertRaises(ValueError): retry_plan(self.run, self.load(), 'new')
    def test_missing_suite(self):
        with patch('bountyops_review.inventory', return_value={'blocked': [], 'node': [], 'vitest': ['src/a.test.ts']}):
            with self.assertRaises(ValueError): retry_plan(self.run, self.load(), 'abc')
    def test_no_failures(self):
        self.report['results'][1]['outcome'] = 'PASS'
        with patch('bountyops_review.inventory', return_value={'blocked': [], 'node': ['src/b.test.mjs'], 'vitest': ['src/a.test.ts']}):
            with self.assertRaises(ValueError): retry_plan(self.run, self.load(), 'abc')
