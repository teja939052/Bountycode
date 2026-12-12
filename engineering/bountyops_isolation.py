"""Reproduce individual frontend suites without changing source or release state."""
import json
from pathlib import Path
import re

from bountyops_diagnostics import ANSI, diagnose_run
from bountyops_routing import inventory, native_summary


def isolation_plan(root, data, run, all_suites=False):
    inv = inventory(root)
    if inv['blocked']:
        raise ValueError('; '.join(inv['blocked']))
    report = diagnose_run(data, run, root)
    targets = []
    allowed = {name: runner for runner in ('node', 'vitest') for name in inv[runner]}
    def add(name, runner):
        if allowed.get(name) != runner:
            raise ValueError(f'Suite missing or runner changed in current checkout: {name}')
        pair = (runner, name)
        if pair not in targets:
            targets.append(pair)
    for finding in report['findings']:
        if finding['kind'] == 'native-test' and finding.get('test_file'):
            add(finding['test_file'], 'node')
        elif finding['kind'] == 'frontend':
            for suite in finding['failed_suites'] + finding['zero_test_suites']:
                name = suite['path']
                if name not in allowed:
                    raise ValueError(f'Suite missing from current inventory: {name}')
                add(name, allowed[name])
    if all_suites:
        for runner in ('node', 'vitest'):
            for name in inv[runner]:
                add(name, runner)
    if not targets:
        raise ValueError('No failed suites identified; use --all to isolate the current inventory.')
    return targets


def vitest_evidence(path, frontend, name):
    """Require the expected file and real assertions; never accept an empty JSON report."""
    try:
        if path.is_symlink() or path.stat().st_size > 32 * 1024 * 1024:
            raise ValueError('Invalid report file')
        data = json.loads(path.read_text(encoding='utf-8'))
        files = data['testResults']
        if not isinstance(files, list) or len(files) != 1:
            raise ValueError('Expected exactly one test file')
        suite = files[0]
        actual = (frontend / suite['name']).resolve()
        if actual != (frontend / name).resolve():
            raise ValueError('Unexpected test file in report')
        assertions = suite['assertionResults']
        if not isinstance(assertions, list):
            raise ValueError('Invalid assertion results')
        failures = []
        for a in assertions:
            if a['status'] == 'failed':
                failures.append({'test': str(a.get('fullName') or a.get('title'))[:500],
                                 'messages': [str(m)[:3000] for m in a.get('failureMessages', [])[:3]]})
        passed = sum(a['status'] == 'passed' for a in assertions)
        return {'complete': True, 'assertions': len(assertions), 'passed': passed,
                'failures': failures, 'suite_message': str(suite.get('message') or '')[:3000],
                'successful': bool(data.get('success') is True and suite.get('status') == 'passed'
                                   and passed > 0 and passed == len(assertions))}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {'complete': False, 'successful': False, 'reason': 'Missing or invalid single-suite JSON evidence'}


def native_evidence(raw, name):
    evidence = native_summary(raw, name)
    # TAP assertion failures have their own diagnostic block. Bound retained text.
    text = ANSI.sub('', raw)
    failures = []
    for m in re.finditer(r'^not ok \d+\s*-?\s*(.*)$', text, re.M):
        rest = text[m.end():]
        block = re.match(r'\n\s+---\n(.*?)^\s+\.\.\.\s*$', rest, re.M | re.S)
        failures.append({'test': m.group(1)[:500], 'messages': [block.group(1)[:3000]] if block else []})
    evidence['failures'] = failures[:20]
    return evidence


def isolated_command(runner, name, output):
    if runner == 'node':
        return ['node', '--test', '--test-concurrency=1', '--test-reporter=tap', name]
    if runner != 'vitest':
        raise ValueError('Unsupported runner')
    return ['npm', 'test', '--', '--maxWorkers=1', '--pool=forks', '--reporter=json',
            '--outputFile', str(output), name]


def classify(result, evidence, raw):
    if result['status'] in ('TIMEOUT', 'INTERRUPTED', 'ERROR'):
        return result['status']
    if re.search(r'Worker (?:exited|terminated) unexpectedly|JavaScript heap out of memory', raw, re.I):
        return 'WORKER_CRASH'
    if not evidence.get('complete'):
        return 'INCOMPLETE'
    if evidence.get('failures'):
        return 'ASSERTION_FAIL'
    if evidence.get('successful') and result['status'] == 'PASS':
        return 'PASS'
    return 'SUITE_FAIL'


def isolate(root, data, run, output, timeout, env, execute, save, git, all_suites=False, retry_targets=None):
    targets = isolation_plan(root, data, run, all_suites) if retry_targets is None else retry_targets
    frontend = root / 'frontend'
    output.mkdir(mode=0o700)
    report = {'schema': 1, 'source_run': data['id'], 'source_commit': data['commit'],
              'current_commit': git('rev-parse', 'HEAD'), 'dirty': bool(git('status', '--porcelain')),
              'scope': ('retry-unsuccessful-suites' if retry_targets is not None else
                        'all-current-frontend-suites' if all_suites else 'historical-failures'),
              'status': 'RUNNING', 'planned': len(targets), 'results': [],
              'note': 'Current checkout reproduction only. No source repair or release authorization.'}
    manifest = output / 'isolation.json'
    save(manifest, report)
    try:
        for i, (runner, name) in enumerate(targets, 1):
            label = f'suite-{i:03d}'
            log = output / (label + '.log')
            structured = output / (label + '.json')
            print(f'[{i}/{len(targets)}] {runner}: {name}', flush=True)
            result = execute(label, isolated_command(runner, name, structured), frontend, log, timeout, env)
            # Limit the portion of a pathological log loaded into memory.
            with log.open('rb') as handle:
                handle.seek(max(0, log.stat().st_size - 2 * 1024 * 1024))
                raw = handle.read().decode('utf-8', errors='replace')
            evidence = native_evidence(raw, name) if runner == 'node' else vitest_evidence(structured, frontend, name)
            outcome = classify(result, evidence, raw)
            report['results'].append({'runner': runner, 'file': name, 'execution': result,
                                      'outcome': outcome, 'evidence': evidence})
            save(manifest, report)
            print(f'  {outcome} ({result["seconds"]}s)', flush=True)
            if outcome != 'PASS':
                for failure in evidence.get('failures', [])[:5]:
                    print('    ', failure['test'])
            if outcome == 'INTERRUPTED':
                break
    except KeyboardInterrupt:
        report['status'] = 'INTERRUPTED'
    finally:
        outcomes = [r['outcome'] for r in report['results']]
        report['counts'] = {k: outcomes.count(k) for k in sorted(set(outcomes))}
        if report['status'] == 'INTERRUPTED' or 'INTERRUPTED' in outcomes:
            report['status'] = 'INTERRUPTED'
        elif len(outcomes) == len(targets) and all(o == 'PASS' for o in outcomes):
            report['status'] = 'PASS'
        else:
            report['status'] = 'NOT_VERIFIED'
        report['current_commit_end'] = git('rev-parse', 'HEAD')
        report['dirty_end'] = bool(git('status', '--porcelain'))
        if report['current_commit_end'] != report['current_commit']:
            report['status'] = 'NOT_VERIFIED'
        save(manifest, report)
    print('Isolation:', report['status'], report['counts'])
    print('Evidence:', manifest)
    print('Original verification report remains unchanged.')
    return 0 if report['status'] == 'PASS' else 1
