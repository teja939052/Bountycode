import os
from pathlib import Path
import sys
import tempfile
import unittest

import bountyops


class GuardTests(unittest.TestCase):
    def setUp(self):
        self.env = {'SUPABASE_DB_URL': 'postgresql+asyncpg://tester:local@127.0.0.1:5432/bountycode_test',
                    'REDIS_URL': 'redis://127.0.0.1:6379/0'}

    def test_local(self):
        self.assertTrue(bountyops.local_services(self.env))

    def test_remote(self):
        self.env['SUPABASE_DB_URL'] = self.env['SUPABASE_DB_URL'].replace('127.0.0.1', 'db.example.com')
        self.assertFalse(bountyops.local_services(self.env))

    def test_wrong_db(self):
        self.env['SUPABASE_DB_URL'] = self.env['SUPABASE_DB_URL'].replace('bountycode_test', 'production')
        self.assertFalse(bountyops.local_services(self.env))

    def test_query_override(self):
        self.env['SUPABASE_DB_URL'] += '?host=db.example.com'
        self.assertFalse(bountyops.local_services(self.env))

    def test_remote_redis(self):
        self.env['REDIS_URL'] = 'redis://redis.example.com:6379/0'
        self.assertFalse(bountyops.local_services(self.env))

    def test_missing(self):
        self.assertFalse(bountyops.local_services({}))

    def test_malformed_port(self):
        self.env['REDIS_URL'] = 'redis://localhost:bad/0'
        self.assertFalse(bountyops.local_services(self.env))


class ExecutionTests(unittest.TestCase):
    def run_case(self, code, timeout=5):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            log = root / 'out.log'
            result = bountyops.execute('test', [sys.executable, '-c', code], root, log, timeout, os.environ.copy())
            return result, log.read_text()

    def test_pass(self):
        result, log = self.run_case('print("evidence")')
        self.assertEqual(result['status'], 'PASS')
        self.assertIn('evidence', log)

    def test_failure(self):
        result, _ = self.run_case('raise SystemExit(7)')
        self.assertEqual(result['status'], 'FAIL')
        self.assertEqual(result['exit_code'], 7)

    def test_timeout(self):
        result, _ = self.run_case('import time; time.sleep(10)', timeout=0.1)
        self.assertEqual(result['status'], 'TIMEOUT')

    def test_missing_command(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            result = bountyops.execute('missing', ['/nonexistent-bountyops-command'], root, root / 'log', 1, {})
            self.assertEqual(result['status'], 'ERROR')


if __name__ == '__main__':
    unittest.main()
