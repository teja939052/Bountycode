"""Bounded mutation testing of the exact, repaired redirect utility.

Measure the independent Phase 11 probe, not the whole application test suite.
No arbitrary code generation, source writes in the checkout, or package installs.
"""
import os
from pathlib import Path
import subprocess
import tempfile

from bountyops_candidates import (TARGET, PROBE, REPAIRED, PROBE_SHA256, PROBE_REVISION,
                                  digest, read_small, probe_evidence)
from bountyops_impact import safe_path, git_bytes

# Single-anchor, deterministic mutations. Some may be equivalent under the
# current contract; a survivor is a review item, not automatically a real bug.
RULES = (
    ('normalized-path-guard', b' || url.pathname.startsWith("//")', b''),
    ('blocked-route-guard', br' || /^\/(?:api|login|register|onboarding|forgot-password|reset-password)(?:\/|$)/i.test(url.pathname)', b''),
    ('encoded-separator-guard', b' || /%2f|%5c/i.test(url.pathname)', b''),
    ('raw-control-guard', br' || /[\\\u0000-\u001f\u007f]/.test(value)', b''),
    ('raw-network-path-guard', b' || value.startsWith("//")', b''),
    ('local-prefix-guard', b' || !value.startsWith("/")', b''),
    ('origin-guard', b'url.origin!==BASE || ', b''),
    ('case-sensitive-blocklist', br'(?:\/|$)/i.test(url.pathname)', br'(?:\/|$)/.test(url.pathname)'),
    ('drop-query', b'return url.pathname+url.search+url.hash;', b'return url.pathname+url.hash;'),
    ('drop-fragment', b'return url.pathname+url.search+url.hash;', b'return url.pathname+url.search;'),
    ('always-fallback', b'return url.pathname+url.search+url.hash;', b'return "/dashboard";'),
    ('return-state-drop-fragment', b'location.pathname+location.search+location.hash', b'location.pathname+location.search'),
)


def mutants(source):
    if digest(source) != REPAIRED:
        raise ValueError('Mutation catalog requires the exact repaired redirect source')
    result = {}
    for name, old, new in RULES:
        if source.count(old) != 1 or old == new:
            raise ValueError('Ambiguous mutation anchor: ' + name)
        result[name] = source.replace(old, new, 1)
    if len(set(result.values())) != len(RULES):
        raise ValueError('Duplicate mutant source')
    return result


def classify(log, execution, seed, count):
    if execution.get('status') == 'INTERRUPTED':
        raise KeyboardInterrupt
    if execution.get('status') not in ('PASS', 'FAIL'):
        return 'INCONCLUSIVE', None, execution.get('status', 'UNKNOWN')
    try:
        evidence = probe_evidence(log, execution, seed, count)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return 'INCONCLUSIVE', None, str(exc)[:300]
    return ('KILLED' if evidence['failed'] else 'SURVIVED'), evidence, None


def run_mutation(root, home, output, seed, count, timeout, env, execute, save):
    if not (0 <= seed <= 0xffffffff and 8 <= count <= 256 and 1 <= timeout <= 120):
        raise ValueError('Require uint32 seed, 8–256 cases, 1–120 seconds per probe')
    source_path, probe_path = safe_path(root, TARGET), safe_path(root, PROBE)
    source, harness = read_small(source_path), read_small(probe_path)
    catalog = mutants(source)
    if digest(harness) != PROBE_SHA256:
        raise ValueError('Independent verifier differs from the reviewed version')
    head = git_bytes(root, 'rev-parse', 'HEAD')
    if home.is_symlink() or (home / 'mutations').is_symlink() or output.parent != home / 'mutations':
        raise ValueError('Unsafe mutation evidence directory')
    os.umask(0o077)
    output.mkdir(parents=True, mode=0o700)
    manifest = output / 'mutation.json'
    report = {'schema': 1, 'status': 'RUNNING', 'target': TARGET, 'commit': head.decode().strip(),
              'source_sha256': digest(source), 'probe_sha256': digest(harness), 'probe_revision': PROBE_REVISION,
              'configuration': {'seed': seed, 'cases': count, 'timeout': timeout},
              'scope': 'Ordinary redirect inputs plus an explicit parser-origin fault; not full application coverage.',
              'planned': list(catalog), 'baseline': None, 'mutants': [], 'score_percent': None}
    save(manifest, report)
    try:
        with tempfile.TemporaryDirectory(prefix='bountyops-mutation-') as tmp:
            work = Path(tmp)
            private_home = work / 'home'
            private_home.mkdir()
            runner, subject = work / 'probe.mjs', work / 'subject.mts'
            runner.write_bytes(harness)
            clean_env = {k: env[k] for k in ('PATH', 'LANG', 'LC_ALL', 'TERM') if k in env}
            clean_env.update(HOME=str(private_home), TMPDIR=str(work))
            for name, raw in [('baseline', source), *catalog.items()]:
                subject.write_bytes(raw)
                log = output / (name + '.json')
                execution = execute(name, ['node', '--experimental-strip-types', '--no-warnings', str(runner), str(seed), str(count)],
                                    work, log, timeout, clean_env, stderr_log=output / (name + '.stderr.log'))
                if read_small(subject) != raw or read_small(runner) != harness:
                    raise ValueError('Temporary subject or verifier changed during execution')
                status, evidence, reason = classify(log, execution, seed, count)
                row = {'id': name, 'status': status, 'source_sha256': digest(raw), 'execution': execution, 'evidence': evidence}
                if reason:
                    row['reason'] = reason
                if name == 'baseline':
                    report['baseline'] = row
                    save(manifest, report)
                    if status != 'SURVIVED':
                        raise ValueError('Unmodified baseline did not pass; mutation score is invalid')
                    print(f'Baseline: {evidence["passed"]}/{evidence["total"]} checks passed')
                else:
                    report['mutants'].append(row)
                    save(manifest, report)
                    print(f'{status:12} {name}' + (f' ({len(evidence["failed"])} failing checks)' if evidence else ''))
        if (read_small(source_path) != source or read_small(probe_path) != harness or
                git_bytes(root, 'rev-parse', 'HEAD') != head):
            raise ValueError('Checkout or selected verifier inputs changed during mutation run')
        counts = {s: sum(r['status'] == s for r in report['mutants']) for s in ('KILLED', 'SURVIVED', 'INCONCLUSIVE')}
        report['counts'] = counts
        report['survivor_review'] = [
            {'id': r['id'], 'classification': 'REVIEW_REQUIRED',
             'note': ('Possibly redundant with raw single-slash and control guards; equivalence not proven. Retain the guard.'
                      if r['id'] == 'origin-guard' else 'Investigate missing assertion or equivalent behavior.')}
            for r in report['mutants'] if r['status'] == 'SURVIVED']
        if counts['INCONCLUSIVE'] or len(report['mutants']) != len(catalog):
            report['status'] = 'NOT_VERIFIED'
            report['reason'] = 'Incomplete mutation evidence; no score issued'
        else:
            report['score_percent'] = round(100 * counts['KILLED'] / len(catalog), 2)
            ordinary = [r['id'] for r in report['mutants']
                        if not any(not case.startswith('fault-') for case in r['evidence']['failed'])]
            report['ordinary_input_survivors'] = ordinary
            report['ordinary_input_score_percent'] = round(100 * (len(catalog) - len(ordinary)) / len(catalog), 2)
            report['status'] = 'GAPS_FOUND' if counts['SURVIVED'] else 'ALL_KILLED'
    except KeyboardInterrupt:
        report['status'] = 'INTERRUPTED'
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        report['status'] = 'NOT_VERIFIED'
        report['reason'] = str(exc)[:500]
    finally:
        save(manifest, report)
    print('Mutation:', report['status'])
    if report['score_percent'] is not None:
        print(f'Combined input + fault score: {report["score_percent"]}% | {report["counts"]}')
        print(f'Ordinary-input score: {report["ordinary_input_score_percent"]}% | survivors: {report["ordinary_input_survivors"]}')
    for item in report.get('survivor_review', []):
        print(f'Review {item["id"]}: {item["note"]}')
    if report.get('reason'):
        print('Reason:', report['reason'])
    print('Evidence:', manifest)
    print('No checkout edits, dependency installation or release authorization.')
    return 0 if report['status'] == 'ALL_KILLED' else 1
