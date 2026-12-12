"""Read-only diagnostics for existing BountyOps evidence; no repair or release authority."""
import json
from pathlib import Path
import re
import shlex

ANSI = re.compile(r'\x1b\[[0-?]*[ -/]*[@-~]')
SUITE = re.compile(r'^\s*❯\s+(\S+?)\s+\((\d+) tests?(?:\s*\|\s*(\d+) failed)?\)')
FAILED = re.compile(r'^\s*[×✗]\s+(.+?)(?:\s+\d+(?:\.\d+)?(?:ms|s))?\s*$')
NODE = re.compile(r'''(?:\bfrom\s*|\bimport\s*|\brequire\s*\(\s*|\bimport\s*\(\s*)['"]node:test['"]''')
VITEST = re.compile(r'''(?:\bfrom\s*|\bimport\s*|\brequire\s*\(\s*|\bimport\s*\(\s*)['"]vitest['"]''')


def read_log(run, step):
    """Only read the expected file in this run, never an arbitrary manifest path."""
    name = step.get('name', '')
    if not re.fullmatch(r'[a-z0-9-]+', name):
        raise ValueError('Invalid step name')
    path = run / (name + '.log')
    if path.is_symlink() or not path.is_file():
        raise ValueError('Log missing or symlinked')
    if path.stat().st_size > 32 * 1024 * 1024:
        raise ValueError('Log exceeds diagnostic size limit')
    return path.read_text(encoding='utf-8', errors='replace')


def source_runner(root, name):
    """Static import evidence, not a JavaScript parser; unknown is not excluded."""
    base = (root / 'frontend').resolve()
    path = (base / name).resolve()
    if not path.is_relative_to(base) or not path.is_file():
        return 'unknown'
    try:
        if path.stat().st_size > 1024 * 1024:
            return 'unknown'
        source = path.read_text(encoding='utf-8')
    except (OSError, UnicodeError):
        return 'unknown'
    node, vitest = bool(NODE.search(source)), bool(VITEST.search(source))
    return 'mixed' if node and vitest else 'node:test' if node else 'vitest' if vitest else 'unknown'


def frontend_findings(raw, root):
    text = ANSI.sub('', raw)
    suites = {}
    current = None
    for line in text.splitlines():
        match = SUITE.match(line)
        if match:
            path, total, failed = match.groups()
            current = suites.setdefault(path, {'path': path, 'tests': int(total),
                'failed': int(failed or 0), 'failed_cases': [], 'runner': source_runner(root, path)})
        elif (re.match(r'^\s*✓\s+\S+\s+\(\d+ tests?\)', line)
              or line.lstrip().startswith(('stderr |', 'stdout |', 'Error:', 'FAIL '))):
            current = None
        elif current is not None and (match := FAILED.match(line)):
            case = match.group(1)
            if case not in current['failed_cases']:
                current['failed_cases'].append(case)
    worker_crash = bool(re.search(r'Worker exited unexpectedly|Worker terminated unexpectedly', text, re.I))
    summary = bool(re.search(r'^\s*Test Files\s+.*(?:passed|failed)', text, re.M))
    zero = [s for s in suites.values() if s['tests'] == 0]
    failures = [s for s in suites.values() if s['failed'] > 0]
    return {'kind': 'frontend', 'worker_crash': worker_crash,
            'complete_summary': summary and not worker_crash,
            'observed_failed_assertions': sum(s['failed'] for s in failures),
            'failed_suites': failures, 'zero_test_suites': zero,
            'node_runner_mismatches': [s['path'] for s in zero if s['runner'] == 'node:test'],
            'unresolved_zero_suites': [s['path'] for s in zero if s['runner'] != 'node:test']}


def audit_findings(raw):
    try:
        data = json.loads(raw)
        if not isinstance(data, dict) or data.get('error'):
            raise ValueError('Registry or audit error')
        counts = data['metadata']['vulnerabilities']
        entries = data['vulnerabilities']
        if not isinstance(counts, dict) or not isinstance(entries, dict):
            raise ValueError('Unexpected audit schema')
        if type(counts.get('total')) is not int or counts['total'] < 0 or counts['total'] != len(entries):
            raise ValueError('Inconsistent audit totals')
        packages = []
        for name, info in entries.items():
            fix = info.get('fixAvailable')
            major = isinstance(fix, dict) and fix.get('isSemVerMajor') is True
            packages.append({'package': name, 'severity': info['severity'],
                'direct': info.get('isDirect') is True,
                'fix': 'major-review' if major else 'candidate' if fix else 'unavailable',
                'target': {k: fix[k] for k in ('name', 'version') if k in fix} if isinstance(fix, dict) else None})
        return {'kind': 'npm-audit', 'counts': counts, 'packages': packages}
    except (ValueError, KeyError, TypeError, AttributeError):
        return {'kind': 'audit-unreadable', 'reason': 'Invalid, incomplete or error audit JSON; no clean bill of health.'}


def diagnose_run(data, run, root):
    findings = []
    for step in data['steps']:
        name, status = step['name'], step['status']
        if status == 'PASS' and name not in ('npm-audit', 'npm-production-audit'):
            continue
        item = {'step': name, 'status': status}
        if status in ('BLOCKED', 'TIMEOUT', 'INTERRUPTED', 'ERROR'):
            item.update(kind='execution-incomplete', reason='Check execution prerequisites or process termination; no confirmed root cause.')
        elif name.startswith('frontend-node-'):
            item.update(kind='native-test', test_file=step.get('test_file'), summary=step.get('test_summary'),
                        reason='Inspect this native suite log; do not remove it from verification.')
        elif name in ('frontend-tests', 'npm-audit', 'npm-production-audit'):
            try:
                raw = read_log(run, step)
                item.update(frontend_findings(raw, root) if name == 'frontend-tests' else audit_findings(raw))
            except (OSError, ValueError) as exc:
                item.update(kind='evidence-unavailable', reason=str(exc))
        else:
            item.update(kind='unclassified', reason='Inspect original log before changing code.')
        findings.append(item)
    return {'schema': 1, 'run_id': data['id'], 'commit': data['commit'], 'dirty': data['dirty'],
            'verification_status': data['status'], 'source_note': 'Runner imports are inspected in the current checkout, not reconstructed from historical evidence.',
            'findings': findings}


def print_diagnosis(report):
    print('\nDiagnostic evidence (not release authorization):')
    print(report['source_note'])
    for f in report['findings']:
        print(f"\n{f['step']} [{f['status']}] — {f['kind']}")
        if f['kind'] == 'frontend':
            print('  Worker crash:', f['worker_crash'], '| Complete summary:', f['complete_summary'])
            print('  Observed failed assertions:', f['observed_failed_assertions'])
            for s in f['failed_suites']:
                print(f"  {s['path']}: {s['failed']} failed")
                for case in s['failed_cases']:
                    print('    -', case)
            for s in f['zero_test_suites']:
                print(f"  Zero tests: {s['path']} | source import: {s['runner']}")
            if f['node_runner_mismatches']:
                print('  Candidate runner correction (run from frontend; does not edit files):')
                print('    node --test --test-concurrency=1 ' + shlex.join(f['node_runner_mismatches']))
            paths = [s['path'] for s in f['failed_suites']] + f['unresolved_zero_suites']
            if paths:
                print('  Targeted Vitest reproduction (run from frontend):')
                print('    npm test -- --maxWorkers=1 ' + shlex.join(paths))
            if f['worker_crash']:
                print('  Worker exit cause unresolved; inspect isolated tests and kernel OOM logs.')
        elif f['kind'] == 'native-test':
            print('  Native test file:', f.get('test_file'), '| Summary:', f.get('summary'))
            print(' ', f['reason'])
        elif f['kind'] == 'npm-audit':
            print('  Counts:', f['counts'])
            for p in f['packages']:
                print(f"  {p['severity']:9} {p['package']} | {'direct' if p['direct'] else 'transitive'} | {p['fix']}", p['target'] or '')
            print('  Fix candidates are not verified upgrades. Do not force-upgrade.')
        else:
            print(' ', f.get('reason', 'Inspect original evidence.'))
