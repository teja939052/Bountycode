"""Fixed paced local HTTP workload; no unbounded queues or security bypasses."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import time

from bountyops_load import request, percentile, register_accounts

# (workers, batches, interval seconds). Identity uses at most 48 reads total,
# plus two registrations, after the supervisor's existing cooldown.
PLANS = {'health': (16, 20, 1), 'identity': (4, 12, 5)}


def stage(kind, require_owned, accounts=()):
    if kind not in PLANS or (kind == 'health' and accounts) or (kind == 'identity' and len(accounts) != 2):
        raise ValueError('Unsupported fixed workload')
    workers, batches, interval = PLANS[kind]
    start = time.monotonic()
    rows, summaries = [], []
    overruns = 0
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for batch in range(batches):
            require_owned()
            began = time.monotonic()
            results = list(pool.map(lambda i: request(kind, accounts[i % 2] if accounts else None), range(workers)))
            require_owned()
            rows.extend(results)
            elapsed = time.monotonic() - began
            missed = elapsed > interval
            overruns += int(missed)
            passed = sum(r['pass'] is True for r in results)
            summaries.append({'batch':batch+1,'passed':passed,'elapsed_seconds':round(elapsed,3),
                              'p95_ms':percentile([r['ms'] for r in results],.95),'overrun':missed})
            if passed != workers or missed:
                break
            # No catch-up bursts or queued requests. Never retry failed requests.
            if batch+1 < batches:
                time.sleep(max(0, interval-elapsed))
    require_owned()
    elapsed = time.monotonic()-start
    latencies = [r['ms'] for r in rows]
    passed = sum(r['pass'] is True for r in rows)
    requested = workers*batches
    return {'kind':kind,'workers':workers,'interval_seconds':interval,'requested':requested,
            'completed':len(rows),'passed':passed,'batch_overruns':overruns,'batches':summaries,
            'status':'PASS' if passed == requested and len(rows)==requested and not overruns else 'NOT_VERIFIED',
            'http_statuses':dict(Counter(str(r['status']) for r in rows)),
            'failure_reasons':dict(Counter(r['reason'] for r in rows if not r['pass'])),
            'elapsed_seconds':round(elapsed,3),'requests_per_second':round(len(rows)/max(elapsed,1e-9),2),
            'p50_ms':percentile(latencies,.5),'p95_ms':percentile(latencies,.95),'max_ms':percentile(latencies,1)}


def audit(require_owned):
    report = {'schema':'bountyops.sustained/v1','status':'NOT_VERIFIED','stages':[], 'issues':[], 'release_authorized':False,
              'limitations':['Fixed paced batches, not continuous open-loop traffic or a production capacity certificate.',
                             'Health exempt from pinned IP limiter; 48 identity reads and two registrations only.',
                             'Batch interval is a probe scheduling budget, not a production latency SLO.',
                             'Local direct HTTP, legacy auth; no compiler, billing or learning traffic.',
                             'Two synthetic accounts may remain; no deletion, no retries, no limiter changes.',
                             'Clean environment is not an OS sandbox.']}
    try:
        for kind in ('health','identity'):
            require_owned()
            accounts = register_accounts(require_owned) if kind=='identity' else ()
            row = stage(kind,require_owned,accounts)
            report['stages'].append(row)
            print(f"{row['status']} sustained: {kind} {row['passed']}/{row['requested']} p95={row['p95_ms']}ms rps={row['requests_per_second']} overruns={row['batch_overruns']}",flush=True)
            if row['status']!='PASS':
                report['issues'].append(kind+' workload incomplete or failed')
                return report
        require_owned()
        report['status']='PASS'
    except Exception as exc:
        report['issues'].append(type(exc).__name__)
    return report
