"""Isolated npm advisory analysis and review-only lockfile candidates."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import tempfile
from urllib.parse import urlsplit
from uuid import uuid4

from bountyops_diagnostics import audit_findings
from bountyops_dependency_graph import explain_advisories, requested_manifest

SEVERITIES = ('info', 'low', 'moderate', 'high', 'critical')
FILES = ('package.json', 'package-lock.json')
LIMIT = 32 * 1024 * 1024


def read_bytes(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > LIMIT:
        raise ValueError(f'Missing, symlinked or oversized file: {path.name}')
    return path.read_bytes()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def lock_packages(raw, manifest):
    lock = json.loads(raw)
    if lock.get('lockfileVersion') not in (2, 3) or not isinstance(lock.get('packages'), dict):
        raise ValueError('Require npm lockfile v2/v3 with package inventory')
    packages = lock['packages']
    root = packages.get('', {})
    if manifest.get('workspaces') or root.get('workspaces'):
        raise ValueError('Workspace dependency graphs need a separate policy')
    for key in ('dependencies', 'devDependencies', 'optionalDependencies', 'peerDependencies'):
        if root.get(key, {}) != manifest.get(key, {}):
            raise ValueError(f'Lockfile root does not match manifest: {key}')
        for name, spec in manifest.get(key, {}).items():
            if not isinstance(spec, str) or not re.fullmatch(r'[\dA-Za-z.*^~<>=| +\-]+', spec):
                raise ValueError(f'Non-registry dependency specification: {name}')
    for path, item in packages.items():
        if not path:
            continue
        if not path.startswith('node_modules/') or '..' in path.split('/') or item.get('link'):
            raise ValueError('Local or linked package requires manual review')
        resolved = item.get('resolved')
        if resolved:
            url = urlsplit(resolved)
            if url.scheme != 'https' or url.netloc != 'registry.npmjs.org' or url.query or url.fragment:
                raise ValueError(f'Non-public-registry package source: {path}')
    return packages


def parse_npm_json(raw):
    """Parse stdout only; preserve stderr separately and never accept partial JSON."""
    try:
        data = json.loads(raw)
    except ValueError as exc:
        raise ValueError('npm stdout is not valid JSON; inspect the step stdout and stderr logs') from exc
    if not isinstance(data, dict):
        raise ValueError('Unexpected npm JSON root; expected an object')
    if data.get('error'):
        error = data['error']
        code = error.get('code') if isinstance(error, dict) else None
        label = code if isinstance(code, str) and re.fullmatch(r'[A-Za-z0-9_-]{1,60}', code) else 'unknown'
        raise ValueError(f'npm reported error {label}; inspect the step logs')
    return data


def resolver_crash(raw):
    """Recognize only the observed npm internal null-graph error."""
    try:
        error = json.loads(raw).get('error')
        return isinstance(error, dict) and error.get('summary') == "Cannot read properties of null (reading 'edgesOut')"
    except (ValueError, AttributeError):
        return False


def update_targets(audits):
    # Prioritize compatible production findings; do not request major upgrades.
    scope = 'production' if audits['production']['counts']['total'] else 'all'
    names = sorted({p['package'] for p in audits[scope]['packages'] if p['fix'] == 'candidate'})
    if any(not re.fullmatch(r'(?:@[a-z0-9][a-z0-9._-]*/)?[a-z0-9][a-z0-9._-]*', n) for n in names):
        raise ValueError('Invalid npm update target; manual review required')
    if not names:
        raise ValueError('No compatible advisory targets for resolver fallback')
    return scope, names


def npm_environment(work, base_env, registry):
    # npm rejects loading the same config file twice, even /dev/null.
    user_config = work / 'empty-user.npmrc'
    global_config = work / 'empty-global.npmrc'
    user_config.write_text('', encoding='utf-8')
    global_config.write_text('', encoding='utf-8')
    env = {k: v for k, v in base_env.items() if k in ('PATH', 'LANG', 'LC_ALL', 'TERM')}
    env.update(HOME=str(work), TMPDIR=str(work), npm_config_cache=str(work / 'cache'),
               npm_config_userconfig=str(user_config), npm_config_globalconfig=str(global_config),
               npm_config_registry=registry, npm_config_ignore_scripts='true',
               npm_config_update_notifier='false', npm_config_force='false')
    return env


def validated_audit(raw):
    parse_npm_json(raw)
    result = audit_findings(raw)
    if result['kind'] != 'npm-audit':
        raise ValueError('Invalid npm advisory schema or package totals; inspect the step stdout log')
    counts = result['counts']
    if any(type(counts.get(s, 0)) is not int or counts.get(s, 0) < 0 for s in SEVERITIES):
        raise ValueError('Invalid advisory severity counts')
    actual = {s: 0 for s in SEVERITIES}
    for p in result['packages']:
        if p['severity'] not in actual:
            raise ValueError('Unknown advisory severity')
        actual[p['severity']] += 1
    if any(actual[s] != counts.get(s, 0) for s in SEVERITIES):
        raise ValueError('Advisory severity totals do not match packages')
    return result


def changes(before, after, manifest):
    direct = set().union(*(manifest.get(k, {}) for k in ('dependencies', 'devDependencies', 'optionalDependencies', 'peerDependencies')))
    return [{'path': p, 'before': before.get(p, {}).get('version'),
             'after': after.get(p, {}).get('version'), 'direct': p.removeprefix('node_modules/') in direct,
             'metadata_changed': before.get(p) != after.get(p)}
            for p in sorted((before.keys() | after.keys()) - {''}) if before.get(p) != after.get(p)]


def compare_audits(before, after):
    a = {p['package']: SEVERITIES.index(p['severity']) for p in before['packages']}
    b = {p['package']: SEVERITIES.index(p['severity']) for p in after['packages']}
    return {'removed': sorted(a.keys() - b.keys()), 'new': sorted(b.keys() - a.keys()),
            'worsened': sorted(p for p in a.keys() & b.keys() if b[p] > a[p]),
            'improved': sorted(p for p in a.keys() & b.keys() if b[p] < a[p])}


def dependency_run(root, reports, candidate, execute, save, git, base_env, *, upgrade=None, output=None):
    """Never install into or modify the checkout. A candidate is not an approved fix."""
    import os
    os.umask(0o077)
    reports.mkdir(parents=True, exist_ok=True, mode=0o700)
    run = output if output is not None else reports / (dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid4().hex[:8])
    if run.parent != reports:
        raise ValueError('Audit output must be inside its report directory')
    run.mkdir(mode=0o700)
    data = {'schema': 1, 'status': 'BLOCKED', 'commit': git('rev-parse', 'HEAD'), 'steps': [],
            'candidate_requested': candidate, 'registry': 'https://registry.npmjs.org/'}
    frontend = root / 'frontend'
    try:
        if frontend.is_symlink() or (frontend / '.npmrc').exists() or (frontend / '.npmrc').is_symlink():
            raise ValueError('Custom frontend npm configuration requires manual review')
        original = {name: read_bytes(frontend / name) for name in FILES}
        manifest = json.loads(original['package.json'])
        before = lock_packages(original['package-lock.json'], manifest)
        expected_manifest = manifest
        if upgrade is not None:
            expected_manifest, data['upgrade'] = requested_manifest(manifest, before, upgrade)
        data['input_sha256'] = {k: digest(v) for k, v in original.items()}
        with tempfile.TemporaryDirectory(prefix='bountyops-npm-') as tmp:
            work = Path(tmp)
            for name, raw in original.items():
                (work / name).write_bytes(raw)
            env = npm_environment(work, base_env, data['registry'])
            def run_npm(name, args, timeout=180):
                print('Running', name, flush=True)
                step = execute(name, ['npm', *args, '--ignore-scripts', '--package-lock-only', '--json'],
                               work, run / (name + '.log'), timeout, env,
                               stderr_log=run / (name + '.stderr.log'))
                data['steps'].append(step)
                save(run / 'dependencies.json', data)
                if step['status'] not in ('PASS', 'FAIL') or step.get('exit_code') not in (0, 1):
                    raise ValueError(f'{name} did not complete normally ({step["status"]}, exit={step.get("exit_code")}); inspect the step logs')
                return read_bytes(run / (name + '.log')).decode('utf-8')
            def audit_pair(prefix):
                results = {}
                for scope, args in (('all', ['audit']), ('production', ['audit', '--omit=dev'])):
                    raw = run_npm(prefix + '-' + scope, args)
                    result = validated_audit(raw)
                    if prefix == 'before':
                        data.setdefault('graph', {})[scope] = explain_advisories(before, json.loads(raw))
                    if data['steps'][-1]['exit_code'] != int(result['counts']['total'] > 0):
                        raise ValueError('Audit exit code disagrees with advisory evidence')
                    results[scope] = result
                return results
            data['before'] = audit_pair('before')
            if any((work / name).read_bytes() != raw for name, raw in original.items()):
                raise ValueError('Read-only audit unexpectedly changed package files')
            data['status'] = 'AUDIT_CLEAN' if not data['before']['all']['counts']['total'] and not data['before']['production']['counts']['total'] else 'FINDINGS'
            if (candidate or upgrade is not None) and data['status'] == 'FINDINGS':
                if upgrade is not None:
                    (work / 'package.json').write_text(json.dumps(expected_manifest, indent=2) + '\n', encoding='utf-8')
                    raw_upgrade = run_npm('candidate-upgrade', ['install', '--no-audit', '--no-fund'], 300)
                    if raw_upgrade.strip():
                        parse_npm_json(raw_upgrade)
                    if data['steps'][-1]['exit_code'] != 0:
                        raise ValueError('Explicit upgrade resolution failed; inspect the step logs')
                else:
                    raw_fix = run_npm('candidate-fix', ['audit', 'fix', '--no-fund'], 300)
                    if data['steps'][-1]['exit_code'] == 1 and resolver_crash(raw_fix):
                        # Never reuse a graph or lockfile potentially mutated by a crashed resolver.
                        scope, targets = update_targets(data['before'])
                        data['fallback'] = {'reason': 'npm internal edgesOut error', 'scope': scope, 'targets': targets}
                        work = work / 'fresh-update'
                        work.mkdir(mode=0o700)
                        for name, raw in original.items():
                            (work / name).write_bytes(raw)
                        env = npm_environment(work, base_env, data['registry'])
                        raw_update = run_npm('candidate-update', ['update', '--no-audit', '--no-fund', *targets], 300)
                        if raw_update.strip():
                            parse_npm_json(raw_update)
                        if data['steps'][-1]['exit_code'] != 0:
                            raise ValueError('Compatible npm update failed; inspect the step logs')
                    else:
                        fix = parse_npm_json(raw_fix)
                        if not isinstance(fix.get('audit'), dict):
                            raise ValueError('Unexpected npm fix response; no candidate exported')
                        validated_audit(json.dumps(fix['audit']))
                proposed_manifest = read_bytes(work / 'package.json')
                if (json.loads(proposed_manifest) != expected_manifest or
                        (upgrade is None and proposed_manifest != original['package.json'])):
                    raise ValueError('Candidate changed package manifest beyond the requested upgrade')
                proposed = read_bytes(work / 'package-lock.json')
                after = lock_packages(proposed, expected_manifest)
                if upgrade is not None and after.get('node_modules/' + data['upgrade']['name'], {}).get('version') != data['upgrade']['version']:
                    raise ValueError('Resolved root package does not match the requested exact version')
                data['changes'] = changes(before, after, expected_manifest)
                data['after'] = audit_pair('after')
                if read_bytes(work / 'package-lock.json') != proposed or read_bytes(work / 'package.json') != proposed_manifest:
                    raise ValueError('Post-candidate audit unexpectedly changed package files')
                data['comparison'] = {k: compare_audits(data['before'][k], data['after'][k]) for k in ('all', 'production')}
                regressions = any(v['new'] or v['worsened'] for v in data['comparison'].values())
                improvement = any(v['removed'] or v['improved'] for v in data['comparison'].values())
                data['status'] = 'CANDIDATE_REVIEW' if proposed != original['package-lock.json'] and improvement and not regressions else 'NO_IMPROVING_CANDIDATE'
                if data['status'] == 'CANDIDATE_REVIEW':
                    if any(read_bytes(frontend / name) != raw for name, raw in original.items()) or git('rev-parse', 'HEAD') != data['commit']:
                        raise ValueError('Checkout dependency inputs changed during analysis')
                    (run / 'candidate-package-lock.json').write_bytes(proposed)
                    data['candidate_sha256'] = digest(proposed)
                    if upgrade is not None:
                        (run / 'candidate-package.json').write_bytes(proposed_manifest)
                        data['candidate_manifest_sha256'] = digest(proposed_manifest)
        if any(read_bytes(frontend / name) != raw for name, raw in original.items()) or git('rev-parse', 'HEAD') != data['commit']:
            raise ValueError('Checkout dependency inputs changed during analysis')
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        data['status'] = 'BLOCKED'
        data['reason'] = str(exc)
        (run / 'candidate-package-lock.json').unlink(missing_ok=True)
        data.pop('candidate_sha256', None)
        (run / 'candidate-package.json').unlink(missing_ok=True)
        data.pop('candidate_manifest_sha256', None)
    finally:
        save(run / 'dependencies.json', data)
    print('Dependency status:', data['status'])
    for stage in ('before', 'after'):
        for scope, result in data.get(stage, {}).items():
            print(stage, scope, result['counts'])
            if stage == 'before':
                for p in result['packages']:
                    print(' ', p['severity'], p['package'], p['fix'])
    if data.get('upgrade'):
        print('Explicit upgrade:', data['upgrade'])
    for finding in data.get('graph', {}).get('production', []):
        for node in finding['nodes']:
            for chain in node['chains'][:2]:
                print('Production chain:', ' -> '.join(f"{edge['name']} ({edge['range']})" for edge in chain), '| installed:', node['version'])
            if node['unresolved']:
                print('Unresolved production chain:', node['path'])
    if data.get('fallback'):
        print('Resolver fallback:', data['fallback']['scope'], ', '.join(data['fallback']['targets']))
    if data.get('reason'):
        print('Blocked:', data['reason'])
        if data['steps']:
            step = data['steps'][-1]
            print('Last npm step:', step['name'], '| exit:', step.get('exit_code'))
            print('Stdout:', run / (step['name'] + '.log'))
            print('Stderr:', run / (step['name'] + '.stderr.log'))
    if data.get('candidate_sha256'):
        print('Review-only lockfile:', run / 'candidate-package-lock.json')
        print('Changed package entries:', len(data['changes']))
        if data.get('candidate_manifest_sha256'):
            print('Review-only manifest:', run / 'candidate-package.json')
    print('Evidence:', run / 'dependencies.json')
    print('No dependency installation, checkout edits or release authorization. Candidate needs independent tests.')
    return 0 if data['status'] == 'AUDIT_CLEAN' else 1
