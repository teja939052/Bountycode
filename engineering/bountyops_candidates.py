"""Exact-source repair rules with independent, review-only verification.

No arbitrary patches, test rewrites, package installs or checkout mutations.
The initial rule is intentionally limited to one known pure TypeScript function.
"""
import difflib
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

from bountyops_impact import safe_path, git_bytes
from bountyops_incidents import RUN, read_run, current_match

TARGET = 'frontend/src/utils/returnTo.ts'
RULE = 'redirect-normalized-path-v1'
ORIGINAL = 'b71f59ecba219de6de51cc035c967ce33afa29e7edcd7646919a55f79d346050'
REPAIRED = 'ef0c3a5539ad40ff4392eed9b953f492c09ff4db11de56777d3c4c713e34ee96'
FAILURES = {
    'BountyOps generated redirect properties rejects or safely normalizes ambiguous paths',
    'BountyOps generated redirect properties keeps generated inputs local and idempotent',
}
PROBE = 'engineering/bountyops_repair_probe.mjs'
PROBE_REVISION = 3
PROBE_SHA256 = 'aea737c9de226001ae648305d57c957bedb5ef102b777c37a5b0505d79e5ad07'
CONTRACT_IDS = {
    'raw-tab', 'raw-newline', 'raw-cr', 'raw-nul', 'raw-del',
    'relative', 'query-only', 'fragment-only', 'network-same-origin',
    'network-same-origin-port', 'case-login', 'case-register', 'case-api',
    'case-onboarding', 'case-forgot', 'case-reset',
}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read_small(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 1024 * 1024:
        raise ValueError('Missing or unsupported candidate input')
    return path.read_bytes()


def generate(original):
    if digest(original) != ORIGINAL:
        raise ValueError('No exact-source repair rule for this revision')
    needle = b'    if(url.origin!==BASE || '
    if original.count(needle) != 1:
        raise ValueError('Ambiguous repair anchor')
    replacement = (b'    // Dot-segment normalization can create a network-path reference.\n'
                   b'    // Validate the returned pathname, not just the original input and parsed origin.\n'
                   b'    if(url.origin!==BASE || url.pathname.startsWith("//") || ')
    candidate = original.replace(needle, replacement, 1)
    if digest(candidate) != REPAIRED:
        raise ValueError('Unexpected generated source fingerprint')
    return candidate


def expected_ids(count):
    return ({f'counterexample-{i}' for i in range(4)} | {f'ordinary-{i}' for i in range(4)} |
            {f'invalid-{i}' for i in range(12)} | {f'contract-{i}' for i in CONTRACT_IDS} |
            {f'return-state-{i}' for i in range(3)} | {'fault-parser-foreign-origin'} | {f'generated-{i}' for i in range(count)} |
            {f'preserve-{i}' for i in range(count)})


def probe_evidence(log, execution, seed, count):
    data = json.loads(read_small(log))
    if (not isinstance(data, dict) or data.get('schema') != 1 or data.get('seed') != seed or data.get('count') != count):
        raise ValueError('Unexpected verifier configuration')
    rows = data['results']
    if not isinstance(rows, list) or len(rows) != len(expected_ids(count)):
        raise ValueError('Incomplete verifier evidence')
    results = {}
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get('id'), str) or row['id'] in results or type(row.get('passed')) is not bool:
            raise ValueError('Invalid or duplicate verifier case')
        results[row['id']] = row['passed']
    if set(results) != expected_ids(count):
        raise ValueError('Unexpected verifier case identities')
    passed = all(results.values())
    if execution.get('status') != ('PASS' if passed else 'FAIL') or execution.get('exit_code') != (0 if passed else 1):
        raise ValueError('Verifier process and evidence disagree')
    return {'total': len(results), 'passed': sum(results.values()), 'failed': sorted(k for k,v in results.items() if not v), 'log_sha256': digest(read_small(log))}


def select_failure(root, home, run_id):
    if not RUN.fullmatch(run_id):
        raise ValueError('Invalid historical run ID')
    run = safe_path(home, 'discovery/' + run_id)
    if home.is_symlink() or not run.is_dir():
        raise ValueError('Invalid historical report directory')
    def known(commit):
        return subprocess.run(['git', 'merge-base', '--is-ancestor', commit, 'HEAD'], cwd=root,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15).returncode == 0
    observations, issues = read_run(root, run, 'discovery', known)
    if issues:
        raise ValueError('Historical run has incomplete evidence')
    front = [o for o in observations if o['suite'] == 'frontend-properties' and o['outcome'] == 'ASSERTION_FAIL']
    if len(front) != 1:
        raise ValueError('No supported frontend assertion failure')
    obs = front[0]
    if {k for k,v in obs['cases'].items() if v != 'passed'} != FAILURES or any(obs['cases'].get(k) != 'failed' for k in FAILURES):
        raise ValueError('Failure identities do not match the supported repair rule')
    if obs['source_hashes'].get(TARGET) != ORIGINAL:
        raise ValueError('Historical source is outside the exact repair rule')
    # All other selected frontend sources, especially the original tests, must match.
    unchanged = {k:v for k,v in obs['source_hashes'].items() if k != TARGET}
    if not current_match(root, unchanged):
        raise ValueError('Historical test or selected supporting source changed')
    return obs, unchanged


def run_candidate(root, home, output, run_id, timeout, env, execute, save):
    if not 1 <= timeout <= 120:
        raise ValueError('Candidate timeout must be 1–120 seconds per probe')
    obs, unchanged = select_failure(root, home, run_id)
    original = git_bytes(root, 'show', obs['commit'] + ':' + TARGET)
    candidate = generate(original)
    source = safe_path(root, TARGET)
    current = read_small(source)
    if current not in (original, candidate):
        raise ValueError('Current source differs from both supported revisions; no patch generated')
    probe_path = safe_path(root, PROBE)
    harness = read_small(probe_path)
    if digest(harness) != PROBE_SHA256:
        raise ValueError('Independent verifier differs from the reviewed version')
    head = git_bytes(root, 'rev-parse', 'HEAD')
    seed, count = obs['config']['seed'], obs['config']['cases']
    if home.is_symlink() or (home / 'repairs').is_symlink() or output.parent != home / 'repairs':
        raise ValueError('Unsafe repair evidence directory')
    os.umask(0o077)
    output.mkdir(parents=True, mode=0o700)
    manifest = output / 'candidate.json'
    report = {'schema': 1, 'status': 'RUNNING', 'rule': RULE, 'source_run': run_id,
              'historical_report_sha256': obs['report_sha256'], 'historical_case_evidence_sha256': obs['case_evidence_sha256'],
              'historical_commit': obs['commit'], 'current_commit': head.decode().strip(), 'configuration': obs['config'],
              'target': TARGET, 'original_sha256': ORIGINAL, 'candidate_sha256': REPAIRED,
              'current_sha256': digest(current), 'verifier_sha256': digest(harness),
              'verifier_revision': PROBE_REVISION, 'results': [],
              'policy': 'Security-auth: human review mandatory; no automatic application or release.',
              'scope': 'Independent pure-function Node probes only; not full Vitest, browser, integration or release verification.'}
    save(manifest, report)
    try:
        with tempfile.TemporaryDirectory(prefix='bountyops-candidate-') as tmp:
            work = Path(tmp)
            private_home = work / 'home'
            private_home.mkdir()
            runner = work / 'probe.mjs'
            runner.write_bytes(harness)
            subject = work / 'subject.mts'
            clean_env = {k:env[k] for k in ('PATH','LANG','LC_ALL','TERM') if k in env}
            clean_env.update(HOME=str(private_home), TMPDIR=str(work))
            for name, raw in (('before', original), ('after', candidate)):
                subject.write_bytes(raw)
                log = output / (name + '.json')
                err = output / (name + '.stderr.log')
                execution = execute(name, ['node', '--experimental-strip-types', '--no-warnings', str(runner), str(seed), str(count)], work, log, timeout, clean_env, stderr_log=err)
                if read_small(subject) != raw or read_small(runner) != harness:
                    raise ValueError('Verifier or subject changed during execution')
                if execution.get('status') == 'INTERRUPTED':
                    raise KeyboardInterrupt
                evidence = probe_evidence(log, execution, seed, count)
                report['results'].append({'stage': name, 'execution': execution, 'evidence': evidence})
                save(manifest, report)
                print(f'{name}: {evidence["passed"]}/{evidence["total"]} independent checks passed')
                if name == 'before' and not {f'counterexample-{i}' for i in range(4)} <= set(evidence['failed']):
                    raise ValueError('Known defect did not reproduce; no candidate exported')
                if name == 'before' and any(k.startswith(('ordinary-', 'invalid-', 'preserve-', 'contract-', 'return-state-')) for k in evidence['failed']):
                    raise ValueError('Baseline has unrelated contract failures')
                if name == 'after' and evidence['failed']:
                    raise ValueError('Candidate failed independent verification')
        if (read_small(source) != current or read_small(probe_path) != harness or not current_match(root, unchanged)
                or git_bytes(root, 'rev-parse', 'HEAD') != head):
            raise ValueError('Checkout or selected verifier inputs changed during verification')
        if current == candidate:
            report['status'] = 'REPLAY_VERIFIED'
            report['note'] = 'Current source already equals the verified candidate. No patch exported.'
        else:
            patch = ''.join(difflib.unified_diff(original.decode().splitlines(keepends=True), candidate.decode().splitlines(keepends=True),
                                                fromfile='a/' + TARGET, tofile='b/' + TARGET))
            (output / 'candidate.patch').write_text(patch, encoding='utf-8')
            report['patch_sha256'] = digest(patch.encode())
            report['status'] = 'CANDIDATE_REVIEW'
    except KeyboardInterrupt:
        report['status'] = 'INTERRUPTED'
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        report['status'] = 'NOT_VERIFIED'
        report['reason'] = str(exc)[:500]
    finally:
        save(manifest, report)
    print('Repair candidate:', report['status'])
    if report.get('reason'):
        print('Reason:', report['reason'])
    print('Evidence:', manifest)
    print('No checkout edits, test changes, dependency installation or release authorization.')
    return 0 if report['status'] == 'REPLAY_VERIFIED' else 1
