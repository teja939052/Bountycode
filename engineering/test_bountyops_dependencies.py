import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
import tempfile
import unittest

from bountyops_dependencies import (lock_packages, validated_audit, changes, compare_audits,
                                    dependency_run, npm_environment, parse_npm_json, resolver_crash, update_targets)
from bountyops import execute as run_process


def raw(x):
    return json.dumps(x).encode()


def advisory(items):
    counts = {s: 0 for s in ('info', 'low', 'moderate', 'high', 'critical')}
    for severity in items.values():
        counts[severity] += 1
    counts['total'] = len(items)
    return {'metadata': {'vulnerabilities': counts}, 'vulnerabilities': {
        name: {'severity': severity, 'isDirect': True, 'fixAvailable': True} for name, severity in items.items()}}


class DependencyTests(unittest.TestCase):
    def setUp(self):
        self.manifest = {'name': 'fixture', 'dependencies': {'example': '^1.0.0'}}
        self.lock = {'lockfileVersion': 3, 'packages': {'': self.manifest,
                     'node_modules/example': {'version': '1.0.0', 'resolved': 'https://registry.npmjs.org/example/-/example-1.0.0.tgz'}}}
        self.new = json.loads(raw(self.lock))
        self.new['packages']['node_modules/example']['version'] = '1.0.1'
        self.new['packages']['node_modules/example']['resolved'] = 'https://registry.npmjs.org/example/-/example-1.0.1.tgz'

    def test_lock_and_diff(self):
        before = lock_packages(raw(self.lock), self.manifest)
        after = lock_packages(raw(self.new), self.manifest)
        self.assertEqual(changes(before, after, self.manifest), [{'path': 'node_modules/example', 'before': '1.0.0', 'after': '1.0.1', 'direct': True, 'metadata_changed': True}])

    def test_wrong_manifest(self):
        with self.assertRaises(ValueError): lock_packages(raw(self.lock), {'dependencies': {'example': '^2.0.0'}})

    def test_private_registry(self):
        self.lock['packages']['node_modules/example']['resolved'] = 'https://registry.npmjs.org.evil.invalid/example'
        with self.assertRaises(ValueError): lock_packages(raw(self.lock), self.manifest)

    def test_local_spec(self):
        self.manifest['dependencies']['example'] = 'file:../example'
        with self.assertRaises(ValueError): lock_packages(raw(self.lock), self.manifest)

    def test_audit_counts(self):
        a = advisory({'example': 'high'})
        a['metadata']['vulnerabilities']['high'] = 0
        with self.assertRaises(ValueError): validated_audit(json.dumps(a))

    def test_compare(self):
        a = validated_audit(json.dumps(advisory({'a': 'high', 'b': 'low', 'c': 'critical'})))
        b = validated_audit(json.dumps(advisory({'b': 'high', 'c': 'low', 'd': 'low'})))
        self.assertEqual(compare_audits(a,b), {'removed':['a'], 'new':['d'], 'worsened':['b'], 'improved':['c']})

    def run_fixture(self, after=None, mutate=False, malformed=False, candidate=True, clean=False, crash=False, update_fail=False, other_error=False):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            frontend = root / 'frontend'
            frontend.mkdir()
            (frontend / 'package.json').write_bytes(raw(self.manifest))
            (frontend / 'package-lock.json').write_bytes(raw(self.lock))
            calls = []
            def execute(name, argv, cwd, log, timeout, env, *, stderr_log):
                calls.append(name)
                self.assertNotEqual(env['npm_config_userconfig'], env['npm_config_globalconfig'])
                self.assertEqual(Path(env['npm_config_userconfig']).read_text(), '')
                self.assertEqual(Path(env['npm_config_globalconfig']).read_text(), '')
                stderr_log.write_text('npm warn simulated warning\n')
                self.assertNotEqual(cwd, frontend)
                self.assertIn('--ignore-scripts', argv)
                self.assertIn('--package-lock-only', argv)
                self.assertNotIn('--force', argv)
                self.assertNotIn('SUPABASE_DB_URL', env)
                self.assertNotIn('NPM_TOKEN', env)
                result = advisory({} if clean else {'example':'high'}) if name.startswith('before') else advisory(after or {})
                if name == 'candidate-fix' and (crash or other_error):
                    (cwd / 'package-lock.json').write_text('corrupted by failed resolver')
                    log.write_text(json.dumps({'error': {'summary': "Cannot read properties of null (reading 'edgesOut')" if crash else 'unrelated error'}}))
                    return {'name': name, 'status': 'FAIL', 'exit_code': 1}
                if name == 'candidate-update':
                    self.assertEqual((cwd / 'package-lock.json').read_bytes(), raw(self.lock))
                    self.assertEqual((cwd / 'package.json').read_bytes(), raw(self.manifest))
                    self.assertIn('example', argv)
                    self.assertIn('--no-audit', argv)
                    (cwd / 'package-lock.json').write_bytes(raw(self.new))
                    if mutate:
                        (cwd / 'package.json').write_text('{}')
                    log.write_text('' if not update_fail else json.dumps({'error': {'code': 'ERESOLVE'}}))
                    return {'name': name, 'status': 'FAIL' if update_fail else 'PASS', 'exit_code': int(update_fail)}
                if name == 'candidate-fix':
                    (cwd / 'package-lock.json').write_bytes(raw(self.new))
                    if mutate:
                        (cwd / 'package.json').write_text('{}')
                    result = {'audit': result}
                log.write_text('bad json' if malformed else json.dumps(result))
                exit_code = int((result.get('audit', result)['metadata']['vulnerabilities']['total']) > 0)
                return {'name': name, 'status':'FAIL' if exit_code else 'PASS', 'exit_code':exit_code}
            with contextlib.redirect_stdout(io.StringIO()):
                code = dependency_run(root, root / 'reports', candidate, execute,
                                      lambda p,d:p.write_text(json.dumps(d)), lambda *a:'abc',
                                      {'PATH':'/usr/bin','SUPABASE_DB_URL':'secret','NPM_TOKEN':'secret'})
            run = next((root / 'reports').iterdir())
            data = json.loads((run / 'dependencies.json').read_text())
            self.assertEqual((frontend / 'package-lock.json').read_bytes(), raw(self.lock))
            self.assertEqual((frontend / 'package.json').read_bytes(), raw(self.manifest))
            return code, data, (run / 'candidate-package-lock.json').exists(), calls

    def test_candidate(self):
        code, data, exported, calls = self.run_fixture()
        self.assertEqual((code,data['status'],exported,len(calls)), (1,'CANDIDATE_REVIEW',True,5))

    def test_regression(self):
        _, data, exported, _ = self.run_fixture(after={'other':'critical'})
        self.assertEqual(data['status'],'NO_IMPROVING_CANDIDATE')
        self.assertFalse(exported)

    def test_manifest_mutation(self):
        _, data, exported, _ = self.run_fixture(mutate=True)
        self.assertEqual(data['status'],'BLOCKED')
        self.assertFalse(exported)

    def test_malformed(self):
        _, data, exported, _ = self.run_fixture(malformed=True)
        self.assertEqual(data['status'],'BLOCKED')
        self.assertFalse(exported)

    def test_audit_only(self):
        _, data, exported, calls = self.run_fixture(candidate=False)
        self.assertEqual((data['status'],exported,len(calls)), ('FINDINGS',False,2))

    def test_clean(self):
        code, data, exported, calls = self.run_fixture(clean=True)
        self.assertEqual((code,data['status'],exported,len(calls)), (0,'AUDIT_CLEAN',False,2))

    def test_distinct_config_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            env = npm_environment(work, {'PATH': '/usr/bin', 'NPM_TOKEN': 'secret'}, 'https://registry.npmjs.org/')
            self.assertNotEqual(env['npm_config_userconfig'], env['npm_config_globalconfig'])
            self.assertNotIn('NPM_TOKEN', env)
            self.assertEqual(Path(env['npm_config_userconfig']).read_text(), '')
            self.assertEqual(Path(env['npm_config_globalconfig']).read_text(), '')

    @unittest.skipUnless(shutil.which('npm'), 'npm is not installed')
    def test_real_npm_config_load(self):
        # No registry requests, installs, or package execution.
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            env = npm_environment(work, os.environ, 'https://registry.npmjs.org/')
            result = subprocess.run(['npm', '--version'], cwd=work, env=env,
                                    capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertRegex(result.stdout.strip(), r'^\d+\.\d+\.\d+')

    def test_separate_process_streams(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            out, err = work / 'out.log', work / 'err.log'
            step = run_process('fixture', [sys.executable, '-c',
                               "import sys; print('{\"ok\": true}'); print('warning', file=sys.stderr)"],
                               work, out, 5, os.environ.copy(), stderr_log=err)
            self.assertEqual(step['status'], 'PASS')
            self.assertEqual(parse_npm_json(out.read_text()), {'ok': True})
            self.assertEqual(err.read_text().strip(), 'warning')
            self.assertEqual(step['stderr_log'], str(err))

    def test_registry_error_code(self):
        with self.assertRaisesRegex(ValueError, 'EAI_AGAIN'):
            parse_npm_json(json.dumps({'error': {'code': 'EAI_AGAIN', 'detail': 'private detail'}}))

    def test_invalid_stdout_is_not_salvaged(self):
        with self.assertRaisesRegex(ValueError, 'not valid JSON'):
            parse_npm_json('warning\n{}')

    def test_exact_resolver_signature(self):
        self.assertTrue(resolver_crash(json.dumps({'error': {'summary': "Cannot read properties of null (reading 'edgesOut')"}})))
        for value in ('bad json', '[]', '{"error":{"summary":"edgesOut"}}', '{}'):
            self.assertFalse(resolver_crash(value))

    def test_resolver_fallback_candidate(self):
        _, data, exported, calls = self.run_fixture(crash=True)
        self.assertEqual(data['status'], 'CANDIDATE_REVIEW')
        self.assertTrue(exported)
        self.assertEqual(data['fallback']['scope'], 'production')
        self.assertEqual(calls, ['before-all', 'before-production', 'candidate-fix', 'candidate-update', 'after-all', 'after-production'])

    def test_resolver_fallback_failure(self):
        _, data, exported, calls = self.run_fixture(crash=True, update_fail=True)
        self.assertEqual(data['status'], 'BLOCKED')
        self.assertFalse(exported)
        self.assertEqual(calls[-1], 'candidate-update')

    def test_other_error_does_not_retry(self):
        _, data, exported, calls = self.run_fixture(other_error=True)
        self.assertEqual(data['status'], 'BLOCKED')
        self.assertFalse(exported)
        self.assertNotIn('candidate-update', calls)

    def test_fallback_regression_and_manifest_guard(self):
        for kwargs, status in [({'after': {'other': 'critical'}}, 'NO_IMPROVING_CANDIDATE'), ({'mutate': True}, 'BLOCKED')]:
            with self.subTest(kwargs=kwargs):
                _, data, exported, _ = self.run_fixture(crash=True, **kwargs)
                self.assertEqual(data['status'], status)
                self.assertFalse(exported)

    def test_update_targets(self):
        a = validated_audit(json.dumps(advisory({'example': 'high', 'dev-only': 'critical'})))
        b = validated_audit(json.dumps(advisory({'example': 'high'})))
        self.assertEqual(update_targets({'all': a, 'production': b}), ('production', ['example']))
        b['packages'][0]['fix'] = 'major-review'
        with self.assertRaisesRegex(ValueError, 'No compatible'):
            update_targets({'all': a, 'production': b})
        b['packages'][0].update(fix='candidate', package='--force')
        with self.assertRaisesRegex(ValueError, 'Invalid npm update target'):
            update_targets({'all': a, 'production': b})
