"""Read isolation evidence and select exact unsuccessful suites for a retry."""
import json
import re

from bountyops_routing import inventory

OUTCOMES = {'PASS', 'ASSERTION_FAIL', 'SUITE_FAIL', 'TIMEOUT', 'WORKER_CRASH',
            'INCOMPLETE', 'INTERRUPTED', 'ERROR'}


def load_isolation(run, name, data):
    if not re.fullmatch(r'isolation-[0-9a-f]{12}', name):
        raise ValueError('Invalid isolation ID')
    directory = run / name
    path = directory / 'isolation.json'
    if directory.is_symlink() or path.is_symlink() or path.stat().st_size > 32 * 1024 * 1024:
        raise ValueError('Invalid isolation report path')
    report = json.loads(path.read_text(encoding='utf-8'))
    if (not isinstance(report, dict) or report.get('schema') != 1
            or report.get('source_run') != data['id'] or report.get('source_commit') != data['commit']
            or report.get('status') not in ('PASS', 'NOT_VERIFIED', 'INTERRUPTED')):
        raise ValueError('Invalid isolation report identity or status')
    results = report.get('results')
    if not isinstance(results, list) or not results:
        raise ValueError('Missing isolation results')
    seen = set()
    for row in results:
        if (not isinstance(row, dict) or row.get('runner') not in ('node', 'vitest')
                or not isinstance(row.get('file'), str) or row.get('outcome') not in OUTCOMES
                or not isinstance(row.get('evidence'), dict) or row['file'] in seen):
            raise ValueError('Invalid or duplicate suite result')
        seen.add(row['file'])
    return report


def retry_plan(root, report, current_commit):
    if report.get('current_commit') != current_commit or report.get('current_commit_end') != current_commit:
        raise ValueError('Commit changed since isolation; run a new full isolation')
    inv = inventory(root)
    if inv['blocked']:
        raise ValueError('; '.join(inv['blocked']))
    allowed = {name: runner for runner in ('node', 'vitest') for name in inv[runner]}
    targets = []
    for row in report['results']:
        if allowed.get(row['file']) != row['runner']:
            raise ValueError('Suite missing or runner changed: ' + row['file'])
        if row['outcome'] != 'PASS':
            targets.append((row['runner'], row['file']))
    if not targets:
        raise ValueError('No unsuccessful recorded suites to retry; use --all for full verification')
    return targets


def print_review(report):
    print('Isolation:', report['status'], '| scope:', report.get('scope'))
    print('Historical evidence; messages may contain local paths or sensitive data.')
    for row in report['results']:
        if row['outcome'] == 'PASS':
            continue
        print(f"\n{row['outcome']} {row['file']}")
        evidence = row['evidence']
        for failure in evidence.get('failures', [])[:20]:
            print('  Test:', failure.get('test', 'unknown'))
            for message in failure.get('messages', [])[:3]:
                print(str(message)[:3000])
        for key in ('suite_message', 'reason'):
            if evidence.get(key):
                print(str(evidence[key])[:3000])
        if row['outcome'] == 'TIMEOUT':
            print('  Process exceeded its deadline; root cause is not established.')
    print('\nReview does not change source or authorize a release.')
