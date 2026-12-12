"""Coordinated, fail-closed local checks. Not a deployment authorization."""
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import time
from typing import Callable

from bountyops_impact import git_bytes, paths, safe_path
from bountyops_discovery import discover
from bountyops_concurrency import run_race
from bountyops_faults import run_faults
from bountyops_mutation import run_mutation
from bountyops_dependencies import dependency_run


@dataclass(frozen=True)
class Stage:
    name: str
    report: Path
    run: Callable[[], int]
    success: str = 'PASS'


def dotenv_paths(root):
    """Reject active dotenv files at application roots, including ignored ones."""
    found = []
    for base in (root, root / 'backend', root / 'frontend'):
        if base.is_symlink():
            raise ValueError('Symlinked application root')
        for p in base.glob('.env*'):
            if p.name == '.env' or not p.name.endswith(('.example', '.sample', '.template', '.dist')):
                found.append(p.relative_to(root).as_posix())
    return sorted(found)


def fingerprint(root):
    """Hash tracked and nonignored untracked files, including staged changes.

    This is an endpoint comparison, not an immutable checkout or sandbox.
    """
    head = git_bytes(root, 'rev-parse', 'HEAD').decode().strip()
    index = git_bytes(root, 'ls-files', '--stage', '-z')
    if git_bytes(root, 'ls-files', '--unmerged', '-z'):
        raise ValueError('Unmerged index; resolve conflicts first')
    names = sorted(set(paths(git_bytes(root, 'ls-files', '--cached', '--others', '--exclude-standard', '-z'))))
    if not names or len(names) > 100000:
        raise ValueError('Empty or oversized source inventory')
    entries = {}
    total = 0
    for name in names:
        p = safe_path(root, name)
        if not p.exists():
            entries[name] = ['absent']
            continue
        before = p.stat()
        if not stat.S_ISREG(before.st_mode) or before.st_size > 512 * 1024**2:
            raise ValueError('Unsupported or oversized source file: ' + name)
        total += before.st_size
        if total > 4 * 1024**3:
            raise ValueError('Source inventory exceeds 4 GiB fingerprint budget')
        with p.open('rb') as handle:
            digest = hashlib.file_digest(handle, 'sha256').hexdigest()
        after = p.stat()
        if (before.st_ino, before.st_size, before.st_mtime_ns, before.st_mode) != (after.st_ino, after.st_size, after.st_mtime_ns, after.st_mode):
            raise ValueError('Source changed during fingerprint: ' + name)
        entries[name] = [digest, stat.S_IMODE(before.st_mode), before.st_size]
    if (git_bytes(root, 'rev-parse', 'HEAD').decode().strip() != head or
            git_bytes(root, 'ls-files', '--stage', '-z') != index or
            sorted(set(paths(git_bytes(root, 'ls-files', '--cached', '--others', '--exclude-standard', '-z')))) != names):
        raise ValueError('Repository inventory changed during fingerprint')
    return {'head': head, 'index_sha256': hashlib.sha256(index).hexdigest(),
            'tree_sha256': hashlib.sha256(json.dumps(entries, sort_keys=True, separators=(',', ':')).encode()).hexdigest(),
            'files': len(entries), 'bytes': total, 'entries': entries}


def summary(snapshot):
    return {k: v for k, v in snapshot.items() if k != 'entries'}


def evidence(path, head):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 32 * 1024**2:
        raise ValueError('Missing, symlinked or oversized stage evidence')
    raw = path.read_bytes()
    data = json.loads(raw)
    if not isinstance(data, dict) or data.get('commit') != head or not isinstance(data.get('status'), str):
        raise ValueError('Stage evidence does not match the starting commit')
    children = data.get('child_evidence', {})
    if not isinstance(children, dict) or len(children) > 20:
        raise ValueError('Invalid child evidence inventory')
    for name, expected in children.items():
        child = safe_path(path.parent, name)
        if (child == path or not child.is_file() or child.stat().st_size > 32 * 1024**2
                or hashlib.sha256(child.read_bytes()).hexdigest() != expected):
            raise ValueError('Child evidence missing or changed')
    return data, hashlib.sha256(raw).hexdigest()


def verdict(stage, code, data):
    status = data['status']
    if status == 'INTERRUPTED' or any(isinstance(s, dict) and s.get('status') == 'INTERRUPTED' for s in data.get('steps', [])):
        return 'INTERRUPTED'
    if type(code) is not int:
        return 'NOT_VERIFIED'
    if code == 0 and status == stage.success:
        return 'PASS'
    if code != 0 and status in ('REVIEW_REQUIRED', 'BLOCKED'):
        return status
    if code != 0 and stage.success == 'ALL_KILLED' and status == 'GAPS_FOUND':
        return 'REVIEW_REQUIRED'
    if code != 0 and stage.success == 'AUDIT_CLEAN' and status == 'FINDINGS':
        return 'BLOCKED'
    return 'NOT_VERIFIED'


def command_stage(root, output, name, argv, cwd, timeout, env, execute, save, git, validate):
    output.mkdir(parents=True, mode=0o700)
    log = output / 'command.log'
    commit = git('rev-parse', 'HEAD')
    result = execute(name, argv, cwd, log, timeout, env)
    detail = None
    status = result.get('status', 'ERROR')
    if status == 'PASS':
        if result.get('exit_code') != 0:
            status = 'NOT_VERIFIED'
        else:
            try:
                detail = validate(log)
            except (OSError, ValueError) as exc:
                status, detail = 'NOT_VERIFIED', str(exc)
    save(output / 'result.json', {'commit': commit, 'status': status, 'execution': result, 'validation': detail})
    return 0 if status == 'PASS' else 1


def kernel_result(log):
    if log.stat().st_size > 16 * 1024**2:
        raise ValueError('Oversized kernel log')
    raw = log.read_text(encoding='utf-8', errors='replace')
    counts = re.findall(r'^Ran (\d+) tests? in [\d.]+s\s*$', raw, re.M)
    if len(counts) != 1 or int(counts[0]) < 195 or not re.search(r'^OK\s*$', raw, re.M):
        raise ValueError('Missing complete passing kernel summary (minimum Phase 15 inventory)')
    return {'tests': int(counts[0])}


def build_result(directory, bundle_report=None):
    index = directory / 'index.html'
    if directory.is_symlink() or index.is_symlink() or not index.is_file() or not index.stat().st_size:
        raise ValueError('Fresh build index missing')
    assets = []
    entries = {}
    total = 0
    for p in sorted(directory.rglob('*')):
        if p.is_symlink():
            raise ValueError('Symlinked build artifact')
        if p.is_file():
            size = p.stat().st_size
            total += size
            if total > 2 * 1024**3 or len(entries) >= 50000:
                raise ValueError('Build artifact inventory exceeds fingerprint budget')
            with p.open('rb') as handle:
                entries[p.relative_to(directory).as_posix()] = hashlib.file_digest(handle, 'sha256').hexdigest()
            if p.suffix == '.js' and size:
                assets.append(p)
        elif not p.is_dir():
            raise ValueError('Unsupported build artifact')
    if not assets:
        raise ValueError('Fresh JavaScript build assets missing')
    report_evidence = {}
    if bundle_report is not None:
        if (bundle_report.is_symlink() or not bundle_report.is_file() or
                not 0 < bundle_report.stat().st_size <= 128 * 1024**2):
            raise ValueError('Fresh external bundle report missing or invalid')
        with bundle_report.open('rb') as handle:
            report_evidence = {'bundle_report': str(bundle_report),
                               'bundle_report_sha256': hashlib.file_digest(handle, 'sha256').hexdigest()}
    return {'index_bytes': index.stat().st_size, 'javascript_assets': len(assets),
            **report_evidence,
            'artifact_directory': str(directory), 'artifact_files': len(entries),
            'artifact_bytes': total, 'artifact_sha256': hashlib.sha256(json.dumps(entries, sort_keys=True, separators=(',', ':')).encode()).hexdigest(), 'note': 'Local build only; not a deployment artifact approval.'}


def gate_plan(root, output, env, execute, save, git, verify, frontend_timeout, safe):
    clean = {k: v for k, v in env.items() if k not in ('SUPABASE_DB_URL', 'REDIS_URL')}
    clean['PYTHONDONTWRITEBYTECODE'] = '1'
    plan = []
    def add(name, directory, file, fn, success='PASS'):
        plan.append(Stage(name, directory / file, fn, success))
    kernel = output / 'kernel'
    add('kernel', kernel, 'result.json', lambda: command_stage(root, kernel, 'kernel',
        [sys.executable, '-m', 'unittest', 'discover', '-s', 'engineering', '-p', 'test_bountyops*.py'],
        root, 180, clean, execute, save, git, kernel_result))
    baseline = output / 'baseline'
    add('baseline', baseline, 'report.json', lambda: verify(False, frontend_timeout, False, output=baseline))
    build = output / 'build'
    artifacts = build / 'dist'
    bundle_report = build / 'bundle-report.html'
    build_env = {**clean, 'BOUNTYOPS_BUNDLE_REPORT': str(bundle_report.resolve())}
    add('frontend-build', build, 'result.json', lambda: command_stage(root, build, 'frontend-build',
        ['npm', 'run', 'build', '--', '--outDir', str(artifacts), '--emptyOutDir'], root / 'frontend',
        600, build_env, execute, save, git, lambda log: build_result(artifacts, bundle_report)))
    for seed, cases in ((20261211, 64), (42, 256)):
        directory = output / f'discovery-{seed}'
        add(f'discovery-{seed}', directory, 'discovery.json', lambda d=directory, s=seed, c=cases:
            discover(root, d, s, c, 180, env, execute, save, git, safe))
    for workers in (4, 8):
        directory = output / f'race-{workers}'
        add(f'race-{workers}', directory, 'race.json', lambda d=directory, w=workers:
            run_race(root, d, w, 180, env, execute, save, git, safe))
    faults = output / 'faults'
    add('faults', faults, 'faults.json', lambda: run_faults(root, faults, 180, env, execute, save, git, safe))
    for seed, cases in ((20261211, 64), (42, 256)):
        directory = output / 'mutations' / str(seed)
        add(f'mutation-{seed}', directory, 'mutation.json', lambda d=directory, s=seed, c=cases:
            run_mutation(root, output, d, s, c, 30, clean, execute, save), 'ALL_KILLED')
    audit = output / 'dependencies' / 'audit'
    add('npm-audit', audit, 'dependencies.json', lambda: dependency_run(root, audit.parent, False,
        execute, save, git, clean, output=audit), 'AUDIT_CLEAN')
    return plan


def run_gate(root, output, plan, save, safe):
    if output.resolve().is_relative_to(root.resolve()):
        raise ValueError('Gate evidence must be outside the repository')
    if output.parent.is_symlink() or output.parent.parent.is_symlink():
        raise ValueError('Unsafe gate evidence directory')
    if not plan or len({s.name for s in plan}) != len(plan) or len({s.report for s in plan}) != len(plan):
        raise ValueError('Invalid stage inventory')
    if any(not s.report.is_relative_to(output) or '..' in s.report.parts for s in plan):
        raise ValueError('Stage evidence outside gate directory')
    os.umask(0o077)
    output.mkdir(parents=True, mode=0o700)
    manifest = output / 'gate.json'
    data = {'schema': 1, 'status': 'RUNNING', 'release_authorized': False,
            'required': [s.name for s in plan], 'stages': [], 'source_unchanged': False, 'evidence_unchanged': False,
            'scope': 'Selected local checks; not full CI, production readiness, or release authorization.'}
    save(manifest, data)
    try:
        if not safe:
            raise ValueError('Require Python 3.12 and explicit local test database/Redis URLs')
        if dotenv_paths(root):
            raise ValueError('Active dotenv files at application roots; remove from test environment first')
        before = fingerprint(root)
        data['source_before'] = summary(before)
        save(manifest, data)
        for stage in plan:
            if dotenv_paths(root):
                raise ValueError('Active dotenv file appeared during verification')
            print(f'\nGate stage: {stage.name}', flush=True)
            start = time.monotonic()
            row = {'name': stage.name, 'report': str(stage.report), 'status': 'NOT_VERIFIED'}
            try:
                if stage.report.exists() or stage.report.is_symlink():
                    raise ValueError('Stage evidence already exists; refusing reuse')
                code = stage.run()
                report, digest = evidence(safe_path(output, stage.report.relative_to(output).as_posix()), before['head'])
                row.update(exit_code=code, report_status=report['status'], report_sha256=digest,
                           status=verdict(stage, code, report))
            except KeyboardInterrupt:
                row['status'] = 'INTERRUPTED'
            except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as exc:
                row['reason'] = str(exc)[:500]
            row['seconds'] = round(time.monotonic() - start, 2)
            data['stages'].append(row)
            save(manifest, data)
            print('Gate result:', stage.name, row['status'], flush=True)
            if row['status'] == 'INTERRUPTED':
                data['status'] = 'INTERRUPTED'
                break
        after = fingerprint(root)
        data['source_after'] = summary(after)
        data['source_unchanged'] = before == after and not dotenv_paths(root)
        if before != after:
            data['changed_paths'] = [k for k in sorted(before['entries'].keys() | after['entries'].keys())
                                     if before['entries'].get(k) != after['entries'].get(k)][:100]
        data['evidence_unchanged'] = True
        for stage, row in zip(plan, data['stages']):
            try:
                _, digest = evidence(safe_path(output, stage.report.relative_to(output).as_posix()), before['head'])
                if digest != row.get('report_sha256'):
                    raise ValueError('Stage report changed')
            except (OSError, ValueError, TypeError):
                data['evidence_unchanged'] = False
                row['evidence_changed_or_missing'] = True
        if data['status'] != 'INTERRUPTED':
            data['status'] = ('CHECKS_PASSED' if data['source_unchanged'] and data['evidence_unchanged'] and len(data['stages']) == len(plan)
                              and all(r['status'] == 'PASS' for r in data['stages']) else 'NOT_VERIFIED')
    except KeyboardInterrupt:
        data['status'] = 'INTERRUPTED'
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        data['status'] = 'NOT_VERIFIED'
        data['reason'] = str(exc)[:500]
    finally:
        save(manifest, data)
    print('\nGate:', data['status'])
    for row in data['stages']:
        print(f"  {row['status']:16} {row['name']}")
    if data.get('reason'):
        print('Reason:', data['reason'])
    print('Source unchanged:', data['source_unchanged'])
    print('Stage evidence unchanged:', data['evidence_unchanged'])
    print('Evidence:', manifest)
    print('No release authorization or deployment. Review all blocked and incomplete stages.')
    return 0 if data['status'] == 'CHECKS_PASSED' else 1
