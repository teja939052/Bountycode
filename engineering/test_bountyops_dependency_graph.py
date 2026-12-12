import contextlib
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest

from bountyops_dependency_graph import resolve, graph_edges, explain_advisories, requested_manifest
from bountyops_dependencies import dependency_run
from test_bountyops_dependencies import advisory, raw


class GraphTests(unittest.TestCase):
    def setUp(self):
        self.manifest = {'name': 'fixture', 'dependencies': {'@monaco-editor/react': '^4.7.0', 'react-router-dom': '^6.26.0'}, 'devDependencies': {'vite': '^5.4.0'}}
        self.packages = {'': self.manifest,
                         'node_modules/@monaco-editor/react': {'version': '4.7.0', 'peerDependencies': {'monaco-editor': '>= 0.25.0 < 1'}},
                         'node_modules/monaco-editor': {'version': '0.56.0', 'dependencies': {'dompurify': '3.4.8'}},
                         'node_modules/dompurify': {'version': '3.4.8'},
                         'node_modules/react-router-dom': {'version': '6.30.4', 'dependencies': {'react-router': '6.30.4'}},
                         'node_modules/react-router': {'version': '6.30.4'},
                         'node_modules/vite': {'version': '5.4.0'}}
        self.audit = advisory({'dompurify': 'high', 'react-router': 'high'})
        self.audit['vulnerabilities']['dompurify'].update(nodes=['node_modules/dompurify'], via=[{'source': 123, 'range': '<3.5.0', 'severity': 'high'}])
        self.audit['vulnerabilities']['react-router'].update(nodes=['node_modules/react-router'], via=[{'source': 456, 'range': '<7.18.3', 'severity': 'high'}])

    def test_exact_pins_and_peer_chain(self):
        result = explain_advisories(self.packages, self.audit)
        chain = result[0]['nodes'][0]['chains'][0]
        self.assertEqual([e['name'] for e in chain], ['@monaco-editor/react', 'monaco-editor', 'dompurify'])
        self.assertEqual(chain[1]['kind'], 'peerDependencies')
        self.assertEqual(chain[2]['range'], '3.4.8')
        self.assertEqual(result[0]['advisories'][0]['range'], '<3.5.0')
        self.assertEqual(result[1]['nodes'][0]['chains'][0][-1]['range'], '6.30.4')

    def test_nested_resolution_and_peer_ancestor(self):
        self.packages['node_modules/a'] = {'dependencies': {'b': '1'}}
        self.packages['node_modules/a/node_modules/b'] = {'peerDependencies': {'dompurify': '*'}}
        self.packages['node_modules/a/node_modules/dompurify'] = {'version': '2.0.0'}
        self.packages['node_modules/a/node_modules/b/node_modules/dompurify'] = {'version': '1.0.0'}
        self.assertEqual(resolve(self.packages, 'node_modules/a/node_modules/b', 'dompurify'), 'node_modules/a/node_modules/b/node_modules/dompurify')
        self.assertEqual(resolve(self.packages, 'node_modules/a/node_modules/b', 'dompurify', True), 'node_modules/a/node_modules/dompurify')

    def test_cycles_and_unresolved(self):
        self.packages['node_modules/dompurify']['dependencies'] = {'monaco-editor': '*'}
        self.audit['vulnerabilities']['dompurify']['nodes'].append('node_modules/missing')
        result = explain_advisories(self.packages, self.audit)
        self.assertEqual(result[0]['nodes'][0]['chain_count'], 1)
        self.assertTrue(result[0]['nodes'][1]['unresolved'])

    def test_explicit_major(self):
        proposed, info = requested_manifest(self.manifest, self.packages, 'react-router-dom@7.18.3')
        self.assertEqual(proposed['dependencies']['react-router-dom'], '7.18.3')
        self.assertEqual(self.manifest['dependencies']['react-router-dom'], '^6.26.0')
        self.assertFalse(info['peer_promotion'])

    def test_dev_section(self):
        proposed, info = requested_manifest(self.manifest, self.packages, 'vite@8.4.2')
        self.assertEqual(proposed['devDependencies']['vite'], '8.4.2')
        self.assertEqual(info['section'], 'devDependencies')

    def test_peer_promotion(self):
        proposed, info = requested_manifest(self.manifest, self.packages, 'monaco-editor@0.58.0')
        self.assertEqual(proposed['dependencies']['monaco-editor'], '0.58.0')
        self.assertTrue(info['peer_promotion'])

    def test_block_arbitrary_and_nonexact(self):
        for target in ('dompurify@3.5.0', 'unknown@1.0.0', 'vite@latest', 'vite@^8.4.2', 'vite@8.4.2-beta.1', '--force@1.0.0'):
            with self.subTest(target=target), self.assertRaises(ValueError):
                requested_manifest(self.manifest, self.packages, target)

    def run_upgrade(self, mode='good'):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            frontend = root / 'frontend'
            frontend.mkdir()
            original = raw({'lockfileVersion': 3, 'packages': self.packages})
            (frontend / 'package.json').write_bytes(raw(self.manifest))
            (frontend / 'package-lock.json').write_bytes(original)
            calls = []
            def execute(name, argv, cwd, log, timeout, env, *, stderr_log):
                calls.append(name)
                self.assertIn('--package-lock-only', argv)
                self.assertIn('--ignore-scripts', argv)
                self.assertNotIn('--force', argv)
                self.assertNotIn('--legacy-peer-deps', argv)
                self.assertNotEqual(cwd, frontend)
                stderr_log.write_text('')
                if name.startswith('before'):
                    result = self.audit
                elif name == 'candidate-upgrade':
                    manifest = json.loads((cwd / 'package.json').read_text())
                    self.assertEqual(manifest['dependencies']['react-router-dom'], '7.18.3')
                    if mode == 'mutation':
                        manifest['scripts'] = {'postinstall': 'unexpected'}
                        (cwd / 'package.json').write_bytes(raw(manifest))
                    lock = copy.deepcopy(self.packages)
                    lock[''] = manifest
                    lock['node_modules/react-router-dom']['version'] = '7.18.2' if mode == 'wrong-version' else '7.18.3'
                    lock['node_modules/react-router']['version'] = '7.18.3'
                    lock['node_modules/react-router-dom']['dependencies']['react-router'] = '7.18.3'
                    (cwd / 'package-lock.json').write_bytes(raw({'lockfileVersion': 3, 'packages': lock}))
                    result = {'error': {'code': 'ERESOLVE'}} if mode == 'resolver-fail' else {'changed': 2}
                else:
                    result = advisory({'dompurify': 'high', 'new': 'critical'} if mode == 'regression' else {'dompurify': 'high'})
                log.write_text(json.dumps(result))
                code = int(bool(result.get('error')) or result.get('metadata', {}).get('vulnerabilities', {}).get('total', 0) > 0)
                return {'name': name, 'status': 'FAIL' if code else 'PASS', 'exit_code': code}
            with contextlib.redirect_stdout(io.StringIO()):
                dependency_run(root, root / 'reports', False, execute, lambda p,d:p.write_text(json.dumps(d)), lambda *a:'abc', {'PATH':'/usr/bin'}, upgrade='react-router-dom@7.18.3')
            run = next((root / 'reports').iterdir())
            data = json.loads((run / 'dependencies.json').read_text())
            self.assertEqual((frontend / 'package-lock.json').read_bytes(), original)
            self.assertEqual((frontend / 'package.json').read_bytes(), raw(self.manifest))
            return data, calls, (run / 'candidate-package.json').exists(), (run / 'candidate-package-lock.json').exists()

    def test_export_both(self):
        data, calls, manifest, lock = self.run_upgrade()
        self.assertEqual(data['status'], 'CANDIDATE_REVIEW')
        self.assertTrue(manifest and lock)
        self.assertEqual(calls, ['before-all', 'before-production', 'candidate-upgrade', 'after-all', 'after-production'])
        self.assertIn('react-router', data['comparison']['production']['removed'])
        self.assertEqual(len(data['graph']['production']), 2)

    def test_reject_regression(self):
        data, _, manifest, lock = self.run_upgrade('regression')
        self.assertEqual(data['status'], 'NO_IMPROVING_CANDIDATE')
        self.assertFalse(manifest or lock)

    def test_block_mutation_wrong_version_and_resolution_error(self):
        for mode in ('mutation', 'wrong-version', 'resolver-fail'):
            with self.subTest(mode=mode):
                data, calls, manifest, lock = self.run_upgrade(mode)
                self.assertEqual(data['status'], 'BLOCKED')
                self.assertFalse(manifest or lock)
                self.assertNotIn('after-all', calls)
