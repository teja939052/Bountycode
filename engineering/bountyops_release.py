"""Read-only local release evidence inspection and artifact rehearsal. Never deploys."""
import argparse
import json, subprocess, sys, tempfile
from pathlib import Path
from unittest.mock import patch

from bountyops_gate import fingerprint, summary, evidence, verdict, Stage, build_result, dotenv_paths
from bountyops_pipeline import verified_build, preview_artifact
from bountyops_impact import safe_path

EXPECTED = {
    'kernel': 'kernel/result.json', 'baseline': 'baseline/report.json',
    'frontend-build': 'build/result.json',
    'discovery-20261211': 'discovery-20261211/discovery.json',
    'discovery-42': 'discovery-42/discovery.json',
    'race-4': 'race-4/race.json', 'race-8': 'race-8/race.json',
    'faults': 'faults/faults.json',
    'mutation-20261211': 'mutations/20261211/mutation.json',
    'mutation-42': 'mutations/42/mutation.json',
    'npm-audit': 'dependencies/audit/dependencies.json',
    **{name: name+'/result.json' for name in ('interfaces','schema','live-core','live-learning')},
}

def require(condition, message):
    if not condition:
        raise ValueError(message)

def inspect(root, run):
    require(not dotenv_paths(root), 'Active dotenv file')
    require(run.is_dir() and not run.is_relative_to(root), 'Evidence must be outside checkout')
    gate_path = safe_path(run, 'gate.json')
    require(gate_path.is_file() and gate_path.stat().st_size <= 32 * 1024**2, 'Invalid gate file')
    g = json.loads(gate_path.read_text())
    snap = summary(fingerprint(root))
    require(g['schema']==1 and g['release_authorized'] is False, 'Unexpected gate format')
    require(g['source_unchanged'] is True and g['evidence_unchanged'] is True, 'Gate integrity failure')
    require(g['source_before']==g['source_after']==snap, 'Stale source fingerprint')
    require(g['required']==list(EXPECTED) and [s['name'] for s in g['stages']]==list(EXPECTED), 'Incomplete stage inventory')
    blocked = {}
    for s in g['stages']:
        name = s['name']; p = safe_path(run, EXPECTED[name])
        require(Path(s['report'])==p, 'Unexpected report path')
        report, digest = evidence(p, snap['head'])
        require(digest==s['report_sha256'] and report['status']==s['report_status'], 'Changed stage evidence: '+name)
        success = 'ALL_KILLED' if name.startswith('mutation-') else 'AUDIT_CLEAN' if name=='npm-audit' else 'PASS'
        require(verdict(Stage(name,p,lambda: 1,success),s['exit_code'],report)==s['status'], 'Stage verdict mismatch: '+name)
        if s['status']!='PASS': blocked[name]=s['status']
    require(g['status']==('NOT_VERIFIED' if blocked else 'CHECKS_PASSED'), 'Gate verdict mismatch')
    artifact, digest = verified_build(run,snap['head'])
    require(summary(fingerprint(root))==snap and not dotenv_paths(root), 'Source changed during review')
    return blocked, artifact, digest

class SimulatedHealthFailure(Exception): pass

def rehearse(artifact, digest):
    # File restoration only. No server, network call or provider operation.
    with tempfile.TemporaryDirectory(prefix='bountyops-rollback-') as tmp:
        root=Path(tmp); subprocess.run(['git','init','-q',str(root)],check=True)
        (root/'.gitignore').write_text('frontend/dist/\n')
        dist=root/'frontend/dist'; dist.mkdir(parents=True)
        (dist/'index.html').write_text('previous fixture'); (dist/'previous.js').write_text('previous fixture JS')
        old=build_result(dist)['artifact_sha256']
        # No listener is started; skip the port check only in this isolated fixture.
        with patch('bountyops_pipeline.require_free_ports'):
            try:
                with preview_artifact(root,artifact,digest):
                    require(build_result(dist)['artifact_sha256']==digest,'Candidate differs')
                    raise SimulatedHealthFailure()
            except SimulatedHealthFailure:
                require(build_result(dist)['artifact_sha256']==old,'Rollback differs')
            else:
                raise ValueError('Expected simulated failure')
        require(not list(dist.parent.glob('.bountyops-preview-*')),'Unexpected backup residue')

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    parser.add_argument('--rehearse', action='store_true')
    args = parser.parse_args()
    root = Path.cwd().resolve()
    try:
        blocked, artifact, digest = inspect(root, args.run.resolve())
        print('SOURCE AND STAGE EVIDENCE: VERIFIED')
        print('BLOCKERS:', json.dumps(blocked, sort_keys=True))
        print('ARTIFACT SHA256:', digest)
        if args.rehearse:
            rehearse(artifact, digest)
            print('LOCAL FILE RESTORATION REHEARSAL: PASS')
        print('LOCAL CHECKS:', 'BLOCKED' if blocked else 'CHECKS_PASSED')
        return 1 if blocked else 0
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        print('PREFLIGHT REJECTED:', str(exc) if type(exc) is ValueError else type(exc).__name__, file=sys.stderr)
        return 2
    finally:
        print('RELEASE AUTHORIZED: FALSE')
        print('PROVIDER OPERATIONS: NOT EXECUTED')

if __name__ == '__main__':
    sys.exit(main())
