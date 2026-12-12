"""Rebuild a local incident ledger from historical property and race evidence.

A passing comparable retest is evidence, not proof of a root cause or a release.
No log text is copied into the ledger and no test or repair is executed.
"""
import hashlib
import json
import os
import re
import subprocess
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

from bountyops_concurrency import EXPECTED, SOURCES, TEST
from bountyops_discovery import BACK, FRONT
from bountyops_impact import safe_path

RUN = re.compile(r'\d{8}T\d{6}Z-[0-9a-f]{8}')
SHA = re.compile(r'[0-9a-f]{64}')
COMMIT = re.compile(r'[0-9a-f]{40}|[0-9a-f]{64}')
MAX_BYTES = 32 * 1024 * 1024
MAX_RUNS = 2000
FRONT_TEST = 'frontend/' + FRONT
BACK_TEST = 'backend/' + BACK
RACE_TEST = 'backend/' + TEST
FRONT_SOURCES = {FRONT_TEST, 'frontend/src/utils/returnTo.ts',
                 'frontend/src/components/learning/foundation-labs/contracts.ts',
                 'frontend/src/components/learning/foundation-labs/registry.ts'}
BACK_SOURCES = {BACK_TEST, 'backend/app/services/evidence_aggregate.py'}


def bounded(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise ValueError('Missing, symlinked or oversized evidence')
    with path.open('rb') as handle:
        raw = handle.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError('Oversized evidence')
    return raw


def read_json(path):
    raw = bounded(path)
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError('Expected JSON object')
    return data, hashlib.sha256(raw).hexdigest()


def case_name(name):
    if not isinstance(name, str) or not name or len(name) > 500 or any(ord(c) < 32 or ord(c) == 127 for c in name):
        raise ValueError('Invalid test identity')
    return name


def frontend_cases(path, root):
    data, digest = read_json(path)
    files = data['testResults']
    if not isinstance(files, list) or len(files) != 1:
        raise ValueError('Expected exactly one frontend suite')
    suite = files[0]
    if (root / 'frontend' / suite['name']).resolve() != (root / FRONT_TEST).resolve():
        raise ValueError('Frontend evidence belongs to another suite or checkout')
    results = {}
    for a in suite['assertionResults']:
        name = case_name(a.get('fullName') or a.get('title'))
        status = a['status']
        if name in results or status not in ('passed', 'failed', 'pending', 'skipped', 'todo', 'disabled'):
            raise ValueError('Duplicate test identity or unknown result')
        results[name] = status
    if not results or len(results) > 2000:
        raise ValueError('Unexpected frontend case count')
    if all(s == 'passed' for s in results.values()) and (data.get('success') is not True or suite.get('status') != 'passed'):
        raise ValueError('Inconsistent frontend success')
    return results, digest


def xml_cases(path, expected, module):
    raw = bounded(path)
    if b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper():
        raise ValueError('Unexpected XML declarations')
    results = {}
    for node in ET.fromstring(raw).iter('testcase'):
        name = case_name(node.get('name'))
        if name in results or node.get('classname', '').split('.')[-1] != module:
            raise ValueError('Unexpected XML case identity')
        kinds = {child.tag for child in node}
        results[name] = 'error' if 'error' in kinds else 'skipped' if 'skipped' in kinds else 'failed' if 'failure' in kinds else 'passed'
    if set(results) != expected:
        raise ValueError('Incomplete or unexpected XML cases')
    return results, hashlib.sha256(raw).hexdigest()


def number(value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError('Invalid reproduction parameter')
    return value


def source_hashes(data, expected):
    hashes = data['source_hashes']
    if not isinstance(hashes, dict) or not expected <= set(hashes):
        raise ValueError('Missing source fingerprints')
    result = {p: hashes[p] for p in sorted(expected)}
    if any(not isinstance(h, str) or not SHA.fullmatch(h) for h in result.values()):
        raise ValueError('Invalid source fingerprint')
    return result


def checked_suite(root, run, data, name, step, config, report_digest):
    outcome = step.get('outcome')
    if outcome not in ('PASS', 'ASSERTION_FAIL'):
        return None
    ev = step['evidence']
    if ev.get('complete') is not True or data.get('source_unchanged') is not True:
        raise ValueError('Incomplete or unstable evidence')
    execution = step['execution']
    code = execution.get('exit_code')
    if (execution.get('status') != ('PASS' if outcome == 'PASS' else 'FAIL')
            or type(code) is not int or (code == 0) != (outcome == 'PASS')):
        raise ValueError('Inconsistent process outcome')
    if name == 'frontend-properties':
        test, expected, filename = FRONT_TEST, FRONT_SOURCES, 'frontend.json'
        cases, digest = frontend_cases(run / filename, root)
    elif name == 'backend-properties':
        test, expected, filename = BACK_TEST, BACK_SOURCES, 'backend.xml'
        cases, digest = xml_cases(run / filename, {f'test_generated_evidence_sequence[{i}]' for i in range(config['cases'])}, 'test_bountyops_discovery')
    elif name == 'postgres-race':
        test, expected, filename = RACE_TEST, set(SOURCES), 'race.xml'
        cases, digest = xml_cases(run / filename, EXPECTED, 'test_bountyops_concurrency_postgres')
    else:
        raise ValueError('Unknown suite')
    passed = sum(s == 'passed' for s in cases.values())
    if type(ev.get('assertions')) is not int or type(ev.get('passed')) is not int or ev['assertions'] != len(cases) or ev['passed'] != passed:
        raise ValueError('Raw and summary case totals differ')
    summary_failures = ev.get('failures')
    if not isinstance(summary_failures, list):
        raise ValueError('Missing summary failure identities')
    reported = {case_name(f['test']) for f in summary_failures}
    expected_failures = {n for n, status in cases.items() if status == 'failed' or (name != 'frontend-properties' and status != 'passed')}
    if reported != expected_failures or len(reported) != len(summary_failures):
        raise ValueError('Raw and summary failure identities differ')
    if outcome == 'PASS' and (passed != len(cases) or ev.get('successful') is not True or (name == 'frontend-properties' and passed < 5)):
        raise ValueError('Inconsistent pass evidence')
    if outcome == 'ASSERTION_FAIL' and (passed == len(cases) or ev.get('successful') is not False):
        raise ValueError('Inconsistent failure evidence')
    return {'run': run.name, 'suite': name, 'test_file': test, 'config': config,
            'commit': data['commit'], 'source_hashes': source_hashes(data, expected),
            'report_sha256': report_digest, 'case_evidence_sha256': digest,
            'case_evidence': filename, 'outcome': outcome, 'cases': cases}


def read_run(root, run, kind, known_commit):
    filename = 'discovery.json' if kind == 'discovery' else 'race.json'
    data, digest = read_json(run / filename)
    if data.get('schema') != 1 or not isinstance(data.get('commit'), str) or not COMMIT.fullmatch(data['commit']) or not known_commit(data['commit']):
        raise ValueError('Unsupported report or commit outside current history')
    if data.get('status') not in ('PASS', 'NOT_VERIFIED', 'BLOCKED', 'INTERRUPTED'):
        raise ValueError('Report is not finalized')
    if kind == 'discovery':
        config = {'seed': number(data['seed'], 0, 0xffffffff), 'cases': number(data['cases_per_generator'], 8, 256)}
        steps = data['results']
        names = [s['name'] for s in steps]
        if names not in ([], ['frontend-properties'], ['frontend-properties', 'backend-properties']):
            raise ValueError('Unexpected discovery suite order')
    else:
        config = {'workers': number(data['workers'], 2, 8)}
        steps = [{**data, 'name': 'postgres-race'}]
    if data['status'] == 'PASS' and (len(steps) != (2 if kind == 'discovery' else 1) or any(s.get('outcome') != 'PASS' for s in steps)):
        raise ValueError('Inconsistent run pass status')
    observations = []
    incomplete = [] if steps else [{'suite': 'discovery', 'reason': 'No completed suite records'}]
    for step in steps:
        try:
            obs = checked_suite(root, run, data, step['name'], step, config, digest)
            if obs is not None:
                observations.append(obs)
                if any(status not in ('passed', 'failed') for status in obs['cases'].values()):
                    incomplete.append({'suite': step['name'], 'reason': 'Skipped or errored cases; not assertion defects'})
            else:
                incomplete.append({'suite': step['name'], 'reason': 'No comparable completed test evidence'})
        except (OSError, ValueError, KeyError, TypeError, AttributeError, ET.ParseError) as exc:
            incomplete.append({'suite': step['name'], 'reason': type(exc).__name__})
    return observations, incomplete


def triage(suite, case):
    # Explicit authored mapping, not an inference from arbitrary error text.
    if suite == 'frontend-properties' and case.startswith('BountyOps generated redirect properties '):
        return {'domain': 'security-auth', 'inspect': ['frontend/src/utils/returnTo.ts', FRONT_TEST],
                'invariant': 'Returned destination must remain local and normalization must be idempotent.',
                'policy': 'Human review required for authentication changes.'}
    if suite == 'frontend-properties':
        return {'domain': 'learning-ui', 'inspect': [FRONT_TEST, 'frontend/src/components/learning/foundation-labs/contracts.ts', 'frontend/src/components/learning/foundation-labs/registry.ts'],
                'invariant': 'Inspect the exact authored property; no root cause inferred.'}
    if suite == 'backend-properties':
        return {'domain': 'learning-evidence', 'inspect': [BACK_TEST, 'backend/app/services/evidence_aggregate.py'],
                'invariant': 'Independent evidence eligibility, distinct question accounting and replay.'}
    return {'domain': 'database-concurrency', 'inspect': [RACE_TEST, 'backend/app/services/released_assessment.py', 'backend/app/services/postgres_learning.py'],
            'invariant': 'Concurrent assessment ownership, idempotency and durable evidence consistency.',
            'policy': 'Human review required for transaction or authorization changes.'}


def reproduce(suite, config):
    if suite == 'postgres-race':
        return ['bountyops', 'race', '--workers', str(config['workers'])]
    return ['bountyops', 'discover', '--seed', str(config['seed']), '--cases', str(config['cases'])]


def current_match(root, hashes):
    try:
        for name, digest in hashes.items():
            p = safe_path(root, name)
            if not p.is_file() or p.stat().st_size > 4 * 1024 * 1024:
                return False
            with p.open('rb') as f:
                if hashlib.file_digest(f, 'sha256').hexdigest() != digest:
                    return False
        return True
    except (OSError, ValueError):
        return False


def correlate(root, observations):
    # Run IDs contain UTC seconds, not a reliable ordering within a second.
    # Never use a same-second pass to close a failure.
    history = defaultdict(list)
    failed_keys = {(o['suite'], case, tuple(sorted(o['config'].items())))
                   for o in observations for case, status in o['cases'].items() if status == 'failed'}
    for obs in sorted(observations, key=lambda x: x['run']):
        for case, status in obs['cases'].items():
            key = (obs['suite'], case, tuple(sorted(obs['config'].items())))
            if key not in failed_keys:
                continue
            history[key].append({k: v for k, v in obs.items() if k != 'cases'} | {'case_status': status})
    incidents = {}
    for (suite, case, _), events in sorted(history.items()):
        failures = [e for e in events if e['case_status'] == 'failed']
        if not failures:
            continue
        last = failures[-1]
        comparable = [e for e in events if e['run'][:16] > last['run'][:16] and e['case_status'] == 'passed' and e['outcome'] == 'PASS'
                      and e['source_hashes'][e['test_file']] == last['source_hashes'][last['test_file']]]
        retest = comparable[-1] if comparable else None
        if retest:
            changed = sorted(p for p, h in retest['source_hashes'].items() if last['source_hashes'].get(p) != h)
            status = 'RETEST_PASSED_CHANGED_SOURCES' if changed else 'RETEST_PASSED_SAME_SOURCES'
            match = current_match(root, retest['source_hashes'])
        else:
            changed, match, status = [], False, 'OPEN'
        # A newer error, skip, or changed-test run is not evidence of resolution.
        if retest and any(e['run'][:16] >= retest['run'][:16] and (e['case_status'] != 'passed' or e['source_hashes'][e['test_file']] != retest['source_hashes'][retest['test_file']]) for e in events):
            status = 'RETEST_REQUIRED'
        identity = hashlib.sha256(json.dumps([suite, case], ensure_ascii=True).encode()).hexdigest()[:20]
        item = incidents.setdefault(identity, {'id': identity, 'suite': suite, 'case': case, 'triage': triage(suite, case), 'configurations': []})
        item['configurations'].append({'config': last['config'], 'status': status, 'failure_count': len(failures),
            'failures': failures, 'retest': retest, 'changed_selected_sources': changed,
            'current_selected_sources_match_retest': match, 'reproduce': reproduce(suite, last['config'])})
    return list(incidents.values())


def build_ledger(root, home, known_commit):
    observations, issues = [], []
    scanned = 0
    case_count = 0
    if home.is_symlink():
        raise ValueError('Symlinked evidence root')
    for kind in ('discovery', 'races'):
        parent = home / kind
        if parent.is_symlink():
            raise ValueError('Symlinked evidence directory')
        if not parent.exists():
            continue
        for run in sorted(parent.iterdir()):
            if not RUN.fullmatch(run.name):
                continue
            scanned += 1
            if scanned > MAX_RUNS:
                raise ValueError('History exceeds bounded scan limit; no partial ledger saved')
            if run.is_symlink() or not run.is_dir():
                issues.append({'kind': kind, 'run': run.name, 'reason': 'Invalid run directory'})
                continue
            try:
                obs, incomplete = read_run(root, run, kind, known_commit)
                case_count += sum(len(o['cases']) for o in obs)
                observations.extend(obs)
                issues.extend({'kind': kind, 'run': run.name, **i} for i in incomplete)
            except (OSError, ValueError, KeyError, TypeError, AttributeError, ET.ParseError) as exc:
                issues.append({'kind': kind, 'run': run.name, 'reason': type(exc).__name__})
            if case_count > 200000:
                raise ValueError('History exceeds bounded case limit; no partial ledger saved')
    incidents = correlate(root, observations)
    return {'schema': 1, 'status': 'HISTORY_ONLY', 'runs_scanned': scanned,
            'comparable_suite_observations': len(observations), 'issues': issues,
            'incidents': incidents, 'limitations': [
                'Historical discovery and race reports only. Legacy reports have no repository identity; commit ancestry and frontend path checks are partial safeguards.',
                'Selected source fingerprints and unchanged test file are not a complete immutable source, dependency or environment snapshot.',
                'A comparable passing retest is not proof of causality, permanent resolution or release authorization.',
                'Separate test identities may share a root cause. Skips, errors and incomplete executions are not confirmed assertion defects.']}


def run_incidents(root, home):
    cache = {}
    def known(commit):
        if commit not in cache:
            cache[commit] = subprocess.run(['git', 'merge-base', '--is-ancestor', commit, 'HEAD'], cwd=root,
                                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15).returncode == 0
        return cache[commit]
    data = build_ledger(root, home, known)
    os.umask(0o077)
    output = home / 'incidents'
    if output.is_symlink():
        raise ValueError('Symlinked incident directory')
    output.mkdir(parents=True, mode=0o700, exist_ok=True)
    # Unique temporary file avoids following a pre-existing symlink or clobbering another writer.
    import tempfile
    fd, temp = tempfile.mkstemp(prefix='.ledger-', dir=output)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
            f.write('\n')
        Path(temp).replace(output / 'ledger.json')
    finally:
        Path(temp).unlink(missing_ok=True)
    print('Incident history:', data['status'])
    print('Runs scanned:', data['runs_scanned'], '| Comparable suites:', data['comparable_suite_observations'], '| Evidence issues:', len(data['issues']))
    print('Distinct failing test identities:', len(data['incidents']))
    for item in data['incidents']:
        print(f"  {item['id']} {item['triage']['domain']}: {item['case']}")
        for cfg in item['configurations']:
            print(f"    {cfg['status']} {cfg['config']} | failures: {cfg['failure_count']} | current selected source match: {cfg['current_selected_sources_match_retest']}")
            print('    Reproduce:', ' '.join(cfg['reproduce']))
        print('    Inspect:', ', '.join(item['triage']['inspect']))
    print('Evidence:', output / 'ledger.json')
    print('Historical retests only. No application edits, test execution or release authorization.')
    return 0
