"""Run bounded real-PostgreSQL contention probes; never authorize a release."""
import hashlib
import os
import sys

from bountyops_discovery import junit_evidence
from bountyops_impact import safe_path
from bountyops_isolation import classify

TEST = 'tests/test_bountyops_concurrency_postgres.py'
EXPECTED = {'test_concurrent_assessment[same_operation]', 'test_concurrent_assessment[competing_operations]'}
SOURCES = ('backend/' + TEST, 'backend/app/services/released_assessment.py',
           'backend/app/services/postgres_learning.py', 'backend/app/services/evidence_aggregate.py',
           'backend/app/models/learning.py', 'backend/app/models/content.py', 'backend/app/models/identity.py')


def fingerprints(root):
    result = {}
    for name in SOURCES:
        path = safe_path(root, name)
        if not path.is_file() or path.stat().st_size > 4 * 1024 * 1024:
            raise ValueError('Missing or oversized concurrency source: ' + name)
        result[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def run_race(root, output, workers, timeout, env, execute, save, git, backend_safe):
    if not 2 <= workers <= 8 or not 1 <= timeout <= 600:
        raise ValueError('Workers must be 2–8 and timeout 1–600 seconds')
    os.umask(0o077)
    output.mkdir(parents=True, mode=0o700)
    report = output / 'race.json'
    data = {'schema': 1, 'status': 'RUNNING', 'workers': workers,
            'commit': git('rev-parse', 'HEAD'), 'dirty': bool(git('status', '--porcelain')),
            'note': 'Synthetic service-level PostgreSQL races only; not HTTP load or release authorization.'}
    save(report, data)
    if not backend_safe:
        data.update(status='BLOCKED', reason='Require Python 3.12, local test service URLs and no root/backend .env')
    else:
        try:
            hashes = fingerprints(root)
            data['source_hashes'] = hashes
            save(report, data)
            log = output / 'race.log'
            xml = output / 'race.xml'
            command = [sys.executable, '-m', 'pytest', '-q', '-s', TEST, '--junitxml', str(xml)]
            result = execute('postgres-race', command, root / 'backend', log, timeout,
                             {**env, 'BOUNTYOPS_RACE_WORKERS': str(workers)})
            data['execution'] = result
            evidence = junit_evidence(xml, EXPECTED, 'test_bountyops_concurrency_postgres')
            data['evidence'] = evidence
            with log.open('rb') as f:
                f.seek(max(0, log.stat().st_size - 2 * 1024 * 1024))
                raw = f.read().decode('utf-8', errors='replace')
            outcome = classify(result, evidence, raw)
            data['outcome'] = outcome
            data['source_unchanged'] = fingerprints(root) == hashes and git('rev-parse', 'HEAD') == data['commit']
            data['status'] = 'PASS' if outcome == 'PASS' and data['source_unchanged'] else 'NOT_VERIFIED'
            if outcome == 'INTERRUPTED':
                data['status'] = 'INTERRUPTED'
            print(f"  {outcome} ({evidence.get('passed', 0)}/{evidence.get('assertions', 0)} scenarios passed)")
            for failure in evidence.get('failures', []):
                print('  ', failure['test'], '\n  ', '\n'.join(failure['messages'])[:1800])
        except KeyboardInterrupt:
            data['status'] = 'INTERRUPTED'
        except (OSError, ValueError) as exc:
            data.update(status='NOT_VERIFIED', reason=str(exc))
    save(report, data)
    print('Concurrency:', data['status'])
    if data.get('reason'):
        print('Reason:', data['reason'])
    print('Evidence:', report)
    print('Reproduce: bountyops race --workers', workers, '--timeout', timeout)
    return 0 if data['status'] == 'PASS' else 1
