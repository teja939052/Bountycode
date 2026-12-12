"""Unified fresh local verification, never deployment or release authorization."""
import asyncio
from contextlib import contextmanager
import getpass
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from bountyops_gate import Stage, gate_plan, run_gate, dotenv_paths, build_result, evidence
from bountyops_impact import git_bytes, safe_path
from bountyops_interfaces import audit as interfaces_audit
from bountyops_schema import (audit as schema_audit, live_columns)
from bountyops_session import run as session_run, backend_env, require_free_ports


def ignored_dist(root):
    dist = safe_path(root, 'frontend/dist')
    if git_bytes(root, 'ls-files', '-z', '--', 'frontend/dist'):
        raise ValueError('Refusing tracked dist; use an isolated checkout')
    check = subprocess.run(['git', 'check-ignore', '-q', '--', 'frontend/dist/'], cwd=root, timeout=15)
    if check.returncode != 0:
        raise ValueError('frontend/dist must be ignored')
    if dist.exists() and not dist.is_dir():
        raise ValueError('Existing dist is not a directory')
    return dist


def verified_build(output, commit):
    directory = output / 'build' / 'dist'
    manifest, _ = evidence(output/'build/result.json', commit)
    if manifest['status'] != 'PASS':
        raise ValueError('Fresh frontend build did not pass')
    current = build_result(directory, output/'build/bundle-report.html')
    if current != manifest.get('validation'):
        raise ValueError('Fresh build artifact changed or is incomplete')
    return directory, current['artifact_sha256']


@contextmanager
def preview_artifact(root, artifact, expected):
    """Temporarily serve the exact private gate build, preserving existing dist."""
    require_free_ports()
    dist = ignored_dist(root)
    scratch = Path(tempfile.mkdtemp(prefix='.bountyops-preview-', dir=dist.parent))
    backup, copied = scratch/'original-dist', scratch/'gate-dist'
    installed = False
    moved = False
    try:
        shutil.copytree(artifact, copied, symlinks=True)
        if build_result(copied)['artifact_sha256'] != expected:
            raise ValueError('Copied artifact hash mismatch')
        if dist.exists():
            dist.rename(backup)
            moved = True
        copied.rename(dist)
        installed = True
        yield dist
        if build_result(dist)['artifact_sha256'] != expected:
            raise ValueError('Served build artifact changed during session')
    finally:
        # Never delete the original. If restoration fails, retain the backup
        # and expose its location; do not pretend cleanup succeeded.
        try:
            if installed:
                dist.rename(copied)
            if moved:
                backup.rename(dist)
        except OSError as exc:
            raise ValueError('Preview restore failed; inspect '+str(scratch)) from exc
        else:
            shutil.rmtree(scratch)


def record_stage(directory, git, save, name, status, report, children=None):
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    data = {'commit':git('rev-parse','HEAD'), 'status':status, 'stage':name,
            'detail':report, 'release_authorized':False}
    if children is not None:
        data['child_evidence'] = children
    save(directory/'result.json',data)
    return 0 if status == 'PASS' else 1


def interface_stage(root, directory, git, save):
    report = interfaces_audit(root)
    status = {'NO_FINDINGS':'PASS','REVIEW_REQUIRED':'REVIEW_REQUIRED'}.get(report['status'],'NOT_VERIFIED')
    return record_stage(directory,git,save,'interfaces',status,report)


def schema_stage(root, directory, git, save, password):
    report = schema_audit(root, False)
    try:
        live = asyncio.run(live_columns(password))
    except Exception as exc:
        return record_stage(directory,git,save,'schema','NOT_VERIFIED',{'reason':'Local schema inspection failed: '+type(exc).__name__})
    for name, row in report['tables'].items():
        row['live'] = live[name]
        row['live_matches_orm'] = bool(live[name]) and live[name] == row['orm']
    report['live_requested'] = True
    if any(not row['live_matches_orm'] for row in report['tables'].values()):
        report['status'] = 'REVIEW_REQUIRED'
    if report['issues']:
        report['status'] = 'INCOMPLETE'

    migration = root / (
        'backend/supabase/migrations/'
        '20261212182549_analytics_canonical_contract.sql'
    )

    if (migration.is_file()
            and not report['issues']
            and all(r['live_matches_orm']
                    for r in report['tables'].values())):

        from bountyops_discovery import junit_evidence

        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        xml = directory / 'migration.xml'
        log = directory / 'migration.log'

        digest = hashlib.sha256(migration.read_bytes()).hexdigest()

        with log.open('wb') as handle:
            result = subprocess.run(
                [sys.executable, '-m', 'pytest', '-q',
                 'tests/test_bountyops_analytics_migration.py',
                 '--junitxml', str(xml)],
                cwd=root / 'backend',
                env=backend_env(password),
                stdout=handle,
                stderr=subprocess.STDOUT,
                timeout=120
            )

        replay = junit_evidence(
            xml,
            {
                'test_analytics_migration[legacy]',
                'test_analytics_migration[canonical]'
            },
            'test_bountyops_analytics_migration'
        )

        report['migration_replay'] = replay
        report['migration_sha256'] = digest

        if (result.returncode == 0
                and replay.get('complete') is True
                and replay.get('successful') is True
                and replay.get('passed') == 2
                and hashlib.sha256(
                    migration.read_bytes()
                ).hexdigest() == digest):

            report['status'] = 'MIGRATION_REPLAY_VERIFIED'
            report['limitations'].append(
                'Focused analytics migration replay only; '
                'not a complete database migration history replay.'
            )

            return record_stage(
                directory, git, save, 'schema', 'PASS', report,
                {
                    'migration.xml': hashlib.sha256(
                        xml.read_bytes()
                    ).hexdigest(),
                    'migration.log': hashlib.sha256(
                        log.read_bytes()
                    ).hexdigest()
                }
            )

        report['status'] = 'INCOMPLETE'

    status = {'NO_COLUMN_DIFFERENCES':'PASS','REVIEW_REQUIRED':'REVIEW_REQUIRED'}.get(report['status'],'NOT_VERIFIED')
    return record_stage(directory,git,save,'schema',status,report)


def live_stage(root, output, directory, git, save, password, learning):
    directory.mkdir(mode=0o700, parents=True)
    commit = git('rev-parse','HEAD')
    name = 'live-learning' if learning else 'live-core'
    try:
        artifact, digest = verified_build(output, commit)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return record_stage(directory,git,save,name,'BLOCKED',{'reason':'Fresh verified build unavailable: '+type(exc).__name__})
    with preview_artifact(root, artifact, digest):
        result = session_run(root,directory/'session',save,with_browser=not learning,
                             with_student=not learning,with_learning=learning,
                             with_load=not learning,with_sustained=not learning,db_password=password)
    required = ['runtime','learning'] if learning else ['runtime','browser','student','load','sustained']
    children = {}
    reports = {}
    for child in ['session', *required]:
        rel = 'session/'+child+'.json'
        p = safe_path(directory,rel)
        if p.is_file():
            if p.stat().st_size > 32*1024**2:
                raise ValueError('Oversized session evidence')
            raw = p.read_bytes()
            reports[child] = json.loads(raw)
            children[rel] = hashlib.sha256(raw).hexdigest()
    status = 'NOT_VERIFIED'
    cleanup = result.get('cleanup') == {'frontend':'STOPPED','backend':'STOPPED'}
    if result.get('status') == 'INTERRUPTED':
        status = 'INTERRUPTED'
    elif cleanup and reports.get('session') == result:
        if result['status']=='PASS' and all(reports.get(k,{}).get('status')=='PASS' for k in required):
            status = 'PASS'
        elif (learning and reports.get('runtime',{}).get('status')=='PASS'
              and any(c.get('status')=='BLOCKED' for c in reports.get('learning',{}).get('checks',[]))):
            status = 'BLOCKED'
    return record_stage(directory,git,save,name,status,{'session_status':result['status'],
                         'cleanup':result.get('cleanup'), 'artifact_sha256':digest,
                         'required_reports':required, 'issues':result.get('issues',[])},children)


def pipeline_plan(root, output, env, execute, save, git, verify, timeout, safe, password):
    plan = gate_plan(root,output,env,execute,save,git,
                     lambda *args, **kw: verify(*args, **kw, environment=env),timeout,safe)
    # Existing baseline includes real PostgreSQL fixture assessment/planner tests.
    for name, fn in (
        ('interfaces', lambda d:interface_stage(root,d,git,save)),
        ('schema', lambda d:schema_stage(root,d,git,save,password)),
        ('live-core', lambda d:live_stage(root,output,d,git,save,password,False)),
        ('live-learning', lambda d:live_stage(root,output,d,git,save,password,True)),
    ):
        directory = output/name
        plan.append(Stage(name,directory/'result.json',lambda d=directory,f=fn:f(d)))
    return plan


def run_pipeline(root, output, execute, save, git, verify, timeout, local_services):
    try:
        if sys.platform!='linux' or sys.version_info[:2]!=(3,12) or not sys.stdin.isatty():
            raise ValueError('Linux/WSL, Python 3.12 and interactive terminal required')
        if Path(git('rev-parse','--show-toplevel')).resolve()!=root.resolve():
            raise ValueError('Run inside the consolidated Git checkout')
        if dotenv_paths(root):
            raise ValueError('Active dotenv files; use a clean local review checkout')
        ignored_dist(root)
        require_free_ports()
        password = getpass.getpass('Local PostgreSQL test password: ')
        asyncio.run(live_columns(password))
        # Earlier isolated pytest gates explicitly require Redis DB 0; the
        # live supervisor retains DB 15. No flushing or security relaxation.
        env = backend_env(password)
        env['REDIS_URL']='redis://127.0.0.1:6379/0'
        safe = local_services(env)
        plan = pipeline_plan(root,output,env,execute,save,git,verify,timeout,safe,password)
        return run_gate(root,output,plan,save,safe)
    except KeyboardInterrupt:
        print('Pipeline interrupted before completion.',file=sys.stderr)
    except (OSError,ValueError,TypeError,KeyError,subprocess.SubprocessError) as exc:
        # Do not print raw driver connection errors or credentials.
        print('Pipeline blocked:',str(exc) if type(exc) is ValueError else type(exc).__name__,file=sys.stderr)
    except Exception as exc:
        print('Pipeline blocked:',type(exc).__name__,file=sys.stderr)
    return 1
