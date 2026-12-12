"""Bounded, reproducible property probes against explicitly authored app contracts."""
import hashlib
import os
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

from bountyops_isolation import classify, isolated_command, vitest_evidence
from bountyops_impact import safe_path

FRONT = 'src/test/bountyops.discovery.test.ts'
BACK = 'tests/test_bountyops_discovery.py'


def pytest_evidence(path, cases):
    return junit_evidence(path, {f'test_generated_evidence_sequence[{i}]' for i in range(cases)}, 'test_bountyops_discovery')


def junit_evidence(path, expected, module):
    try:
        if path.is_symlink() or path.stat().st_size > 32 * 1024 * 1024:
            raise ValueError('Invalid XML evidence')
        raw = path.read_bytes()
        if b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper():
            raise ValueError('Unexpected XML declarations')
        root = ET.fromstring(raw)
        nodes = list(root.iter('testcase'))
        names = {n.get('name') for n in nodes}
        cases = len(expected)
        if len(nodes) != cases or names != expected or any(n.get('classname', '').split('.')[-1] != module for n in nodes):
            raise ValueError('Unexpected or incomplete pytest cases')
        failures = []
        passed = 0
        for n in nodes:
            bad = [child for child in n if child.tag in ('failure', 'error', 'skipped')]
            if bad:
                failures.append({'test': n.get('name'), 'messages': [(x.text or x.get('message', ''))[:6000] for x in bad]})
            else:
                passed += 1
        return {'complete': True, 'successful': passed == cases, 'assertions': cases,
                'passed': passed, 'failures': failures}
    except (OSError, ValueError, ET.ParseError):
        return {'complete': False, 'successful': False, 'reason': 'Missing or incomplete pytest XML evidence'}


def source_hashes(root):
    result = {}
    for name in ('frontend/' + FRONT, 'backend/' + BACK,
                 'frontend/src/utils/returnTo.ts', 'backend/app/services/evidence_aggregate.py',
                 'frontend/src/components/learning/foundation-labs/contracts.ts',
                 'frontend/src/components/learning/foundation-labs/registry.ts'):
        path = safe_path(root, name)
        if not path.is_file() or path.stat().st_size > 4 * 1024 * 1024:
            raise ValueError('Missing or oversized discovery source: ' + name)
        result[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def discover(root, output, seed, cases, timeout, env, execute, save, git, backend_safe):
    if not 0 <= seed <= 0xffffffff or not 8 <= cases <= 256 or not 1 <= timeout <= 600:
        raise ValueError('Seed must be uint32, cases 8–256, timeout 1–600 seconds')
    hashes = source_hashes(root)
    os.umask(0o077)
    output.mkdir(parents=True, mode=0o700)
    manifest = output / 'discovery.json'
    data = {'schema': 1, 'status': 'RUNNING', 'seed': seed, 'cases_per_generator': cases,
            'commit': git('rev-parse', 'HEAD'), 'dirty': bool(git('status', '--porcelain')),
            'source_hashes': hashes, 'results': [],
            'note': 'Selected synthetic property probes only; not exhaustive or release authorization.'}
    save(manifest, data)
    base_env = {k: v for k, v in env.items() if k not in ('SUPABASE_DB_URL', 'REDIS_URL')}
    base_env.update(BOUNTYOPS_SEED=str(seed), BOUNTYOPS_CASES=str(cases))
    steps = [('frontend-properties', root / 'frontend', isolated_command('vitest', FRONT, output / 'frontend.json'), base_env, True),
             ('backend-properties', root / 'backend', [sys.executable, '-m', 'pytest', '-q', BACK, '--junitxml', str(output / 'backend.xml')],
              {**base_env, **{k: env[k] for k in ('SUPABASE_DB_URL', 'REDIS_URL') if k in env}}, backend_safe)]
    try:
        for name, cwd, command, step_env, allowed in steps:
            print(f'Running {name} (seed={seed}, cases={cases})', flush=True)
            if not allowed:
                result = {'status': 'BLOCKED', 'reason': 'Require Python 3.12, local test service URLs and no root/backend .env'}
                evidence, outcome = {}, 'BLOCKED'
            else:
                log = output / (name + '.log')
                result = execute(name, command, cwd, log, timeout, step_env)
                evidence = (vitest_evidence(output / 'frontend.json', cwd, FRONT) if name.startswith('frontend')
                            else pytest_evidence(output / 'backend.xml', cases))
                with log.open('rb') as handle:
                    handle.seek(max(0, log.stat().st_size - 2 * 1024 * 1024))
                    raw = handle.read().decode('utf-8', errors='replace')
                outcome = classify(result, evidence, raw)
                if name.startswith('frontend') and outcome == 'PASS' and evidence.get('assertions', 0) < 5:
                    outcome = 'INCOMPLETE'
            data['results'].append({'name': name, 'execution': result, 'evidence': evidence, 'outcome': outcome})
            save(manifest, data)
            print(f'  {outcome} ({evidence.get("passed", 0)}/{evidence.get("assertions", 0)} test cases passed)')
            for failure in evidence.get('failures', [])[:5]:
                print('   ', failure['test'])
                for message in failure.get('messages', [])[:1]:
                    print('     ', message[:1200])
            if outcome == 'INTERRUPTED':
                break
    except KeyboardInterrupt:
        data['status'] = 'INTERRUPTED'
    finally:
        outcomes = [r['outcome'] for r in data['results']]
        if data['status'] == 'INTERRUPTED' or 'INTERRUPTED' in outcomes:
            data['status'] = 'INTERRUPTED'
        elif outcomes == ['PASS', 'PASS']:
            data['status'] = 'PASS'
        else:
            data['status'] = 'NOT_VERIFIED'
        try:
            data['source_unchanged'] = source_hashes(root) == hashes and git('rev-parse', 'HEAD') == data['commit']
        except (OSError, ValueError):
            data['source_unchanged'] = False
        if not data['source_unchanged'] and data['status'] == 'PASS':
            data['status'] = 'NOT_VERIFIED'
        save(manifest, data)
    print('Discovery:', data['status'])
    print('Evidence:', manifest)
    print(f'Reproduce: bountyops discover --seed {seed} --cases {cases} --timeout {timeout}')
    return 0 if data['status'] == 'PASS' else 1
