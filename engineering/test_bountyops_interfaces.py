import ast
from pathlib import Path
import tempfile
import unittest
from bountyops_interfaces import audit, bindings, inspect_module


class InterfaceTests(unittest.TestCase):
    def test_object_shadowed_by_stub(self):
        mod = 'app.services.circuit_breaker'
        t = ast.parse('ai_breaker = CircuitBreaker()\nasync def ai_breaker(user_id): return {}\ncompiler_breaker = CircuitBreaker()')
        rows = inspect_module('breaker.py', mod, t, {mod: bindings(t)})
        self.assertEqual({r['rule'] for r in rows}, {'REDEFINITION', 'SERVICE_OBJECT_IS_FUNCTION'})
        self.assertTrue(all(r['line'] == 2 for r in rows))

    def test_healthy_exports(self):
        mod = 'app.services.circuit_breaker'
        t = ast.parse('ai_breaker = CircuitBreaker()\ncompiler_breaker = CircuitBreaker()')
        self.assertEqual(inspect_module('breaker.py', mod, t, {mod: bindings(t)}), [])

    def test_missing_export(self):
        mod = 'app.services.request_metrics'
        t = ast.parse('pass')
        self.assertEqual(inspect_module('metrics.py', mod, t, {mod: bindings(t)})[0]['rule'], 'REQUIRED_EXPORT_MISSING')

    def test_keyword_mismatch_and_alias(self):
        mod = 'app.services.analytics_service'
        target = ast.parse('async def refresh_rollups(): pass')
        caller = ast.parse('from app.services.analytics_service import refresh_rollups as refresh\nasync def work(): await refresh(days=2)')
        rows = inspect_module('main.py', 'app.main', caller, {mod: bindings(target), 'app.main': bindings(caller)})
        self.assertEqual(rows[0]['keyword'], 'days')
        self.assertEqual(rows[0]['rule'], 'UNSUPPORTED_KEYWORD')

    def test_valid_keyword_and_kwargs(self):
        mod = 'app.services.analytics_service'
        caller = ast.parse('from app.services.analytics_service import refresh_rollups\nrefresh_rollups(days=2)')
        for sig in ('days=2', '**kwargs'):
            target = ast.parse(f'def refresh_rollups({sig}): pass')
            self.assertEqual(inspect_module('main.py', 'app.main', caller, {mod: bindings(target), 'app.main': bindings(caller)}), [])

    def test_bom_and_cookie(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'backend/app/services'
            p.mkdir(parents=True)
            (p/'circuit_breaker.py').write_bytes(b'\xef\xbb\xbfai_breaker = X()\ncompiler_breaker = X()\n')
            (p/'request_metrics.py').write_bytes(b'# coding: latin-1\n# caf\xe9\nmetrics = X()\n')
            r = audit(d)
            self.assertEqual(r['status'], 'NO_FINDINGS')
            self.assertEqual(r['files_scanned'], 2)
            self.assertFalse(r['release_authorized'])

    def test_bad_source_and_symlink_are_incomplete(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'backend/app'
            p.mkdir(parents=True)
            (p/'bad.py').write_text('def broken(')
            (p/'link.py').symlink_to(p/'bad.py')
            r = audit(d)
            self.assertEqual(r['status'], 'INCOMPLETE')
            self.assertTrue(any(x['kind'] == 'SyntaxError' for x in r['issues']))
            self.assertTrue(any(x['path'].endswith('link.py') for x in r['issues']))
