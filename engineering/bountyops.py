#!/usr/bin/env python3
"""Local, evidence-first BountyOps baseline runner. No deployment or repair."""
import argparse
from contextlib import ExitStack
import datetime as dt
import json
import os
import re
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time
from urllib.parse import urlsplit
from uuid import uuid4

from bountyops_diagnostics import diagnose_run, print_diagnosis, audit_findings, frontend_findings
from bountyops_routing import inventory, frontend_steps, print_plan, native_summary, vitest_summary
from bountyops_isolation import isolate
from bountyops_review import load_isolation, retry_plan, print_review
from bountyops_dependencies import dependency_run
from bountyops_impact import analyze, print_impact
from bountyops_discovery import discover
from bountyops_concurrency import run_race
from bountyops_incidents import run_incidents
from bountyops_candidates import run_candidate
from bountyops_mutation import run_mutation
from bountyops_faults import run_faults
from bountyops_gate import run_gate, gate_plan
from bountyops_interfaces import audit as audit_interfaces
from bountyops_schema import audit as audit_schema
from bountyops_runtime import audit as audit_runtime
from bountyops_browser import audit as audit_browser
from bountyops_session import run as run_session
from bountyops_pipeline import run_pipeline

ROOT = Path(__file__).resolve().parents[1]
REPORTS = Path.home() / '.bountyops' / 'runs'
BACKEND = ('tests/test_preparation_schedule.py', 'tests/test_planner_progression.py',
           'tests/test_prerequisite_graph.py', 'tests/test_health_readiness.py',
           'tests/test_evidence_aggregate.py',
           'tests/test_bountyops_restored_exports.py',
           'tests/test_bountyops_assessment_middleware.py',
           'tests/test_cresnel_catalogue.py', 'tests/test_static_code_analysis.py',
           'tests/test_company_mock_policy.py', 'tests/test_company_lens.py',
           'tests/test_repair_route_matching.py', 'tests/test_cognitive_checks.py',
           'tests/test_cognitive_protocol.py', 'tests/test_repair_resume_policy.py',
           'tests/test_placement_coverage_audit.py',
           'tests/test_cresnel_review.py', 'tests/test_formative_progress.py',
           'tests/test_learner_briefing.py', 'tests/test_learning_continuity.py',
           'tests/test_practice_visuals.py', 'tests/test_practice_walkthrough.py',
           'tests/test_public_content_export.py', 'tests/test_verify_public_content_release.py',
           'tests/test_public_question_readiness.py', 'tests/test_release_preflight.py',
           'tests/test_revision_visuals.py', 'tests/test_curated_revision.py',
           'tests/test_released_assessment.py',
           'tests/test_released_practice.py', 'tests/test_company_mocks_runtime.py',
           'tests/test_source_analysis.py')
POSTGRES = ('tests/test_independent_assessment_postgres.py',
            'tests/test_foundation_planner_postgres.py',
            'tests/test_bountyops_analytics_rollups.py',
            'tests/test_bountyops_admin_analytics.py',
            'tests/test_bountyops_analytics_migration.py')


def local_services(env):
    """Reject missing, remote or ambiguous connection strings without logging secrets."""
    try:
        db = urlsplit(env.get('SUPABASE_DB_URL', ''))
        redis = urlsplit(env.get('REDIS_URL', ''))
        return (db.scheme == 'postgresql+asyncpg' and db.hostname in ('127.0.0.1', 'localhost')
                and db.port == 5432 and db.path == '/bountycode_test'
                and bool(db.username) and not db.query and not db.fragment
                and redis.scheme == 'redis' and redis.hostname in ('127.0.0.1', 'localhost')
                and redis.port == 6379 and redis.path == '/0'
                and not redis.query and not redis.fragment)
    except ValueError:
        return False


def test_environment():
    # Avoid inheriting production service credentials and unrelated API tokens.
    keys = ('PATH', 'HOME', 'USER', 'LOGNAME', 'LANG', 'LC_ALL', 'TERM',
            'TMPDIR', 'VIRTUAL_ENV', 'SUPABASE_DB_URL', 'REDIS_URL')
    return {k: os.environ[k] for k in keys if k in os.environ}


def stop_process(proc):
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        pass
    # Kill remaining children even if the group leader already exited.
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    proc.wait()


def execute(name, argv, cwd, log, timeout, env, *, stderr_log=None):
    start = time.monotonic()
    result = {'name': name, 'command': list(argv), 'log': str(log), 'exit_code': None}
    with ExitStack() as stack:
        out = stack.enter_context(log.open('w', encoding='utf-8'))
        err = subprocess.STDOUT
        if stderr_log is not None:
            err = stack.enter_context(stderr_log.open('w', encoding='utf-8'))
            result['stderr_log'] = str(stderr_log)
        try:
            proc = subprocess.Popen(argv, cwd=cwd, env=env, stdout=out,
                                    stderr=err, start_new_session=True)
        except OSError as exc:
            out.write(f'Unable to start process: {exc}\n')
            result['status'] = 'ERROR'
        else:
            try:
                result['exit_code'] = proc.wait(timeout=timeout)
                result['status'] = 'PASS' if proc.returncode == 0 else 'FAIL'
            except subprocess.TimeoutExpired:
                stop_process(proc)
                result['status'] = 'TIMEOUT'
            except KeyboardInterrupt:
                stop_process(proc)
                result['status'] = 'INTERRUPTED'
    result['seconds'] = round(time.monotonic() - start, 2)
    return result


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, text=True, timeout=15).strip()


def save(path, data):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
    tmp.replace(path)


def show(data):
    print(f"Run: {data['id']} | commit: {data['commit'][:12]} | {data['status']}")
    print(f"Working tree at start: {'dirty' if data['dirty'] else 'clean'}")
    if data.get('scope'):
        print('Scope:', data['scope'])
    for step in data['steps']:
        print(f"{step['status']:12} {step['name']} ({step.get('seconds', 0)}s)")
        if step.get('reason'):
            print('  ' + step['reason'])
        if step.get('log'):
            print('  ' + step['log'])


def doctor():
    good = True
    for tool in ('git', 'node', 'npm', 'psql', 'redis-cli', 'java', 'gcc'):
        found = shutil.which(tool)
        print(f"{tool:12} {found or 'MISSING'}")
        good &= bool(found)
    python_ok = sys.version_info[:2] == (3, 12)
    print(f'Python       {sys.version.split()[0]} (expected 3.12)')
    env_ok = local_services(os.environ)
    print('Local database/Redis URL guard:', 'PASS' if env_ok else 'BLOCKED')
    print('Repository:', ROOT)
    return 0 if good and python_ok and env_ok else 1


def verify(audit=False, frontend_timeout=300, frontend_only=False, *, output=None, environment=None):
    os.umask(0o077)
    run_id = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid4().hex[:8]
    run = REPORTS / run_id if output is None else output
    run.mkdir(parents=True, mode=0o700)
    run_id = run.name
    data = {'id': run_id, 'commit': git('rev-parse', 'HEAD'),
            'dirty': bool(git('status', '--porcelain')), 'status': 'RUNNING', 'steps': [],
            'scope': 'frontend-only' if frontend_only else 'baseline'}
    manifest = run / 'report.json'
    save(manifest, data)
    env = test_environment() if environment is None else dict(environment)
    backend = ROOT / 'backend'
    frontend = ROOT / 'frontend'
    # The selected baseline tests use local DB/Redis. Refuse local dotenv files
    # rather than accidentally loading credentials from an existing deployment.
    dotenv = any(p.exists() for p in (ROOT / '.env', backend / '.env'))
    safe = local_services(env) and not dotenv and sys.version_info[:2] == (3, 12)
    plan = inventory(ROOT)
    data['frontend_inventory'] = plan
    save(manifest, data)
    print_plan(plan)
    steps = [] if frontend_only else [
        ('backend-compile', [sys.executable, '-m', 'compileall', 'app/', '-q'], backend, 120, True),
        ('backend-node-intake', ['node', '--test', '--test-concurrency=1', '--test-reporter=tap', 'scripts/golden_parametric.test.mjs'], backend, 120, True),
        ('backend-node-walkthroughs', ['node', '--test', '--test-concurrency=1', '--test-reporter=tap', 'scripts/parametric_walkthroughs.test.mjs'], backend, 120, True),
        ('backend-baseline', [sys.executable, '-m', 'pytest', '-q', *BACKEND], backend, 300, safe),
        ('postgres-journeys', [sys.executable, '-m', 'pytest', '-q', *POSTGRES], backend, 600, safe),
    ]
    steps.append(('frontend-typecheck', ['npm', 'run', 'typecheck'], frontend, 180, True))
    steps.extend(frontend_steps(plan, frontend, frontend_timeout))
    if audit:
        steps.extend([('npm-audit', ['npm', 'audit', '--json'], frontend, 120, True),
                      ('npm-production-audit', ['npm', 'audit', '--omit=dev', '--json'], frontend, 120, True)])
    try:
        for name, argv, cwd, timeout, allowed in steps:
            print(f'Running {name} (timeout {timeout}s)...', flush=True)
            if allowed:
                step_env = env if cwd == backend else {k: v for k, v in env.items() if k not in ('SUPABASE_DB_URL', 'REDIS_URL')}
                result = execute(name, argv, cwd, run / (name + '.log'), timeout, step_env)
                if result['status'] in ('PASS', 'FAIL') and (name.startswith(('frontend-node-', 'backend-node-')) or name in ( 'frontend-tests', 'npm-audit', 'npm-production-audit')):
                    raw = (run / (name + '.log')).read_text(encoding='utf-8', errors='replace')
                    if name.startswith(('frontend-node-', 'backend-node-')):
                        evidence = native_summary(raw, argv[-1])
                        result['test_file'] = argv[-1]
                        result['test_summary'] = evidence
                        good = evidence['successful']
                    elif name == 'frontend-tests':
                        evidence = frontend_findings(raw, ROOT)
                        good = (evidence['complete_summary'] and not evidence['zero_test_suites']
                                and not evidence['observed_failed_assertions'] and vitest_summary(raw, len(plan['vitest'])))
                    else:
                        evidence = audit_findings(raw)
                        good = evidence['kind'] == 'npm-audit' and evidence['counts']['total'] == 0
                    if result['status'] == 'PASS' and not good:
                        result.update(status='FAIL', reason='Exit zero without successful complete evidence.')
            else:
                result = {'name': name, 'status': 'BLOCKED', 'reason':
                          ('Runner inventory blocked: ' + '; '.join(plan['blocked']) if name == 'frontend-tests' else
                           'Require Python 3.12, explicit local test URLs and no root/backend .env file.')}
            data['steps'].append(result)
            save(manifest, data)
            print(f"  {result['status']}", flush=True)
            if result['status'] == 'INTERRUPTED':
                break
    except KeyboardInterrupt:
        data['status'] = 'INTERRUPTED'
    finally:
        statuses = {s['status'] for s in data['steps']}
        if data['status'] == 'INTERRUPTED' or 'INTERRUPTED' in statuses:
            data['status'] = 'INTERRUPTED'
        elif len(data['steps']) == len(steps) and statuses == {'PASS'}:
            data['status'] = 'PASS'
        else:
            data['status'] = 'NOT_VERIFIED'
        save(manifest, data)
    show(data)
    print('Evidence:', manifest)
    print('Baseline only: not a production release authorization.')
    return 0 if data['status'] == 'PASS' else 1


def latest():
    paths = sorted(REPORTS.glob('*/report.json'))
    if not paths:
        print('No BountyOps runs found. Run verify first.', file=sys.stderr)
        return None
    return json.loads(paths[-1].read_text(encoding='utf-8'))


def diagnose(data):
    show(data)
    run_id = data['id']
    if not isinstance(run_id, str) or not re.fullmatch(r'\d{8}T\d{6}Z-[0-9a-f]{8}', run_id):
        print('Invalid run ID.', file=sys.stderr)
        return 1
    run = REPORTS / run_id
    if run.is_symlink() or not run.is_dir():
        print('Invalid run directory.', file=sys.stderr)
        return 1
    report = diagnose_run(data, run, ROOT)
    print_diagnosis(report)
    os.umask(0o077)
    save(run / 'diagnosis.json', report)
    print('Diagnostic evidence:', run / 'diagnosis.json')
    return 0 if data['status'] == 'PASS' else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('doctor')
    interfaces = sub.add_parser('interfaces', help='Read-only backend service interface audit')
    interfaces.add_argument('--workspace', type=Path, default=ROOT)
    schema = sub.add_parser('schema', help='Read-only analytics column comparison')
    schema.add_argument('--workspace', type=Path, default=ROOT)
    schema.add_argument('--live', action='store_true', help='Inspect explicit local test database')
    session = sub.add_parser('session', help='Start owned local servers, verify, then stop them')
    session.add_argument('--workspace', type=Path, required=True)
    session.add_argument('--runtime-only', action='store_true', help='Skip browser checks explicitly')
    session.add_argument('--student-journey', action='store_true', help='Opt in to synthetic local legacy-auth API tests (writes test data)')
    session.add_argument('--sustained-load', action='store_true', help='Fixed paced local health and identity workload')
    session.add_argument('--load-baseline', action='store_true', help='Opt in to bounded local HTTP load probe (creates two synthetic accounts)')
    session.add_argument('--learning-journey', action='store_true', help='Opt in to one live released assessment probe with synthetic local students')
    browser = sub.add_parser('browser', help='Anonymous local Chromium route smoke')
    browser.add_argument('--workspace', type=Path, default=ROOT)
    runtime = sub.add_parser('runtime', help='Inspect existing local server processes and HTTP contracts')
    runtime.add_argument('--workspace', type=Path, default=ROOT)
    pipeline = sub.add_parser('pipeline', help='Unified local verification of this Git checkout; never deploy')
    pipeline.add_argument('--frontend-timeout', type=int, default=600)
    gate = sub.add_parser('gate', help='Run all required local verification stages; never deploy')
    gate.add_argument('--frontend-timeout', type=int, default=600)
    sub.add_parser('incidents', help='Rebuild local incident history and comparable retest evidence')
    mutation = sub.add_parser('mutate', help='Measure independent redirect probe strength in temporary source copies')
    mutation.add_argument('--seed', type=int, default=20261211)
    mutation.add_argument('--cases', type=int, default=64)
    mutation.add_argument('--timeout', type=int, default=30)
    candidate = sub.add_parser('repair-candidate', help='Replay a supported historical defect and independently verify a review-only candidate')
    candidate.add_argument('--run', required=True, help='Historical discovery run ID')
    candidate.add_argument('--timeout', type=int, default=30)
    impact = sub.add_parser('impact', help='Read-only change impact and priority test plan')
    impact.add_argument('--base', default='HEAD', help='Comparison commit/ref; includes local changes')
    discovery = sub.add_parser('discover', help='Run bounded seeded property probes against application contracts')
    discovery.add_argument('--seed', type=int, default=20261211)
    discovery.add_argument('--cases', type=int, default=64)
    discovery.add_argument('--timeout', type=int, default=120)
    faults = sub.add_parser('faults', help='Run isolated PostgreSQL assessment fault recovery probes')
    faults.add_argument('--timeout', type=int, default=180)
    race = sub.add_parser('race', help='Run real local PostgreSQL contention probes')
    race.add_argument('--workers', type=int, default=4)
    race.add_argument('--timeout', type=int, default=180)
    dep = sub.add_parser('dependencies', help='Audit npm dependencies in a temporary workspace')
    dep_mode = dep.add_mutually_exclusive_group()
    dep_mode.add_argument('--candidate', action='store_true', help='Generate a review-only compatible lockfile candidate')
    dep_mode.add_argument('--upgrade', metavar='NAME@VERSION', help='Resolve one explicit exact-version upgrade for review only')
    v = sub.add_parser('verify')
    v.add_argument('--audit', action='store_true', help='Query npm advisory registry')
    v.add_argument('--frontend-timeout', type=int, default=300)
    v.add_argument('--frontend-only', action='store_true', help='Run only frontend checks')
    r = sub.add_parser('repair', help='Preview runner correction; no application edits')
    r.add_argument('--verify', action='store_true', help='Execute corrected frontend baseline')
    r.add_argument('--audit', action='store_true', help='Include npm audit when verifying')
    i = sub.add_parser('isolate', help='Reproduce suites individually; preserve original verification evidence')
    selection = i.add_mutually_exclusive_group()
    selection.add_argument('--all', action='store_true', help='Run every discovered frontend suite separately')
    selection.add_argument('--retry', metavar='ISOLATION_ID', help='Retry only unsuccessful suites from this isolation')
    review = sub.add_parser('review', help='Read exact unsuccessful isolation evidence')
    review.add_argument('isolation_id')
    i.add_argument('--timeout', type=int, default=60, help='Per-suite timeout in seconds')
    sub.add_parser('report')
    sub.add_parser('diagnose')
    args = parser.parse_args()
    if args.command == 'session':
        try:
            os.umask(0o077)
            output = REPORTS.parent / 'sessions' / (dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid4().hex[:8])
            report = run_session(args.workspace, output, save, not args.runtime_only, args.student_journey, args.learning_journey, args.load_baseline, args.sustained_load)
            print('SESSION:', report['status'])
            for issue in report['issues']:
                print('Issue:', issue)
            print('Cleanup:', report['cleanup'])
            print('Evidence:', output / 'session.json')
            return 0 if report['status'] == 'PASS' else 1
        except (OSError, ValueError) as exc:
            print('Session blocked:', type(exc).__name__, file=sys.stderr)
            return 1
    if args.command == 'browser':
        try:
            report = audit_browser(args.workspace)
            os.umask(0o077)
            output = REPORTS.parent / 'browser' / (dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid4().hex[:8])
            output.mkdir(parents=True, mode=0o700)
            save(output / 'browser.json', report)
            print('BROWSER:', report['status'])
            for row in report['results']:
                print(row.get('status'), row.get('route'), '->', row.get('finalPath'), 'expected auth:', row.get('expectedAuth'), 'unexpected HTTP:', row.get('unexpectedHttp'), 'page errors:', row.get('pageErrors'), 'console errors:', row.get('consoleErrors'), 'local failures:', row.get('localRequestFailures'), 'blocked local:', row.get('blockedLocal'))
            for issue in report['issues']:
                print('Issue:', issue)
            print('Evidence:', output / 'browser.json')
            return 0 if report['status'] == 'PASS' else 1
        except (OSError, ValueError) as exc:
            print('Browser audit blocked:', type(exc).__name__, file=sys.stderr)
            return 1
    if args.command == 'runtime':
        try:
            report = audit_runtime(args.workspace)
            os.umask(0o077)
            output = REPORTS.parent / 'runtime' / (dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid4().hex[:8])
            output.mkdir(parents=True, mode=0o700)
            save(output / 'runtime.json', report)
            print('RUNTIME:', report['status'])
            for name, proc in report['processes'].items():
                print(name, 'PID', proc['pid'])
            for check in report['checks']:
                print('PASS' if check['pass'] else 'FAIL', check['name'], check.get('http_status', check.get('error_type', '')))
            for issue in report['issues']:
                print('Issue:', issue)
            print('Evidence:', output / 'runtime.json')
            print('Existing local servers only; no restart or release authorization.')
            return 0 if report['status'] == 'PASS' else 1
        except (OSError, ValueError) as exc:
            print('Runtime audit blocked:', type(exc).__name__, file=sys.stderr)
            return 1
    if args.command == 'schema':
        try:
            report = audit_schema(args.workspace, args.live)
            os.umask(0o077)
            output = REPORTS.parent / 'schema' / (dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid4().hex[:8])
            output.mkdir(parents=True, mode=0o700)
            save(output / 'schema.json', report)
            print('SCHEMA:', report['status'])
            for table, row in report['tables'].items():
                print(table)
                print('  ORM only:', ', '.join(row['orm_only']) or '(none)')
                print('  Initial SQL only:', ', '.join(row['initial_sql_only']) or '(none)')
                if 'live' in row:
                    print('  Local matches ORM:', row['live_matches_orm'], '| matches initial SQL:', row['live_matches_initial'])
            for issue in report['issues']:
                print('Issue:', issue)
            print('Evidence:', output / 'schema.json')
            print('Column names only; no DDL, migration replay or release authorization.')
            return 0 if report['status'] == 'NO_COLUMN_DIFFERENCES' else 1
        except (OSError, ValueError, SyntaxError) as exc:
            print('Schema inspection blocked:', type(exc).__name__, file=sys.stderr)
            return 1
    if args.command == 'interfaces':
        try:
            report = audit_interfaces(args.workspace)
            os.umask(0o077)
            output = REPORTS.parent / 'interfaces' / (dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid4().hex[:8])
            output.mkdir(parents=True, mode=0o700)
            save(output / 'interfaces.json', report)
            print('INTERFACES:', report['status'], '| scanned:', report['files_scanned'])
            for entry in report['findings']:
                print(entry['rule'], entry['path'] + ':' + str(entry['line']), entry['symbol'])
            print('Scan issues:', len(report['issues']))
            print('Evidence:', output / 'interfaces.json')
            return 0 if report['status'] == 'NO_FINDINGS' else 1
        except (OSError, ValueError, OverflowError) as exc:
            print('Interface scan blocked:', exc, file=sys.stderr)
            return 1
    if args.command == 'pipeline':
        if not 1 <= args.frontend_timeout <= 3600:
            parser.error('frontend timeout must be 1–3600 seconds')
        output = REPORTS.parent / 'pipelines' / (dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid4().hex[:8])
        return run_pipeline(ROOT, output, execute, save, git, verify, args.frontend_timeout, local_services)
    if args.command == 'gate':
        if not 1 <= args.frontend_timeout <= 3600:
            parser.error('frontend timeout must be 1–3600 seconds')
        env = test_environment()
        safe = local_services(env) and sys.version_info[:2] == (3, 12)
        output = REPORTS.parent / 'gates' / (dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid4().hex[:8])
        try:
            plan = gate_plan(ROOT, output, env, execute, save, git, verify, args.frontend_timeout, safe)
            return run_gate(ROOT, output, plan, save, safe)
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            print('Gate blocked:', exc, file=sys.stderr)
            return 1
    if args.command == 'mutate':
        output = REPORTS.parent / 'mutations' / (dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid4().hex[:8])
        try:
            return run_mutation(ROOT, REPORTS.parent, output, args.seed, args.cases, args.timeout, test_environment(), execute, save)
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
            print('Mutation blocked:', exc, file=sys.stderr)
            return 1
    if args.command == 'repair-candidate':
        output = REPORTS.parent / 'repairs' / (dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid4().hex[:8])
        try:
            return run_candidate(ROOT, REPORTS.parent, output, args.run, args.timeout, test_environment(), execute, save)
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
            print('Repair candidate blocked:', exc, file=sys.stderr)
            return 1
    if args.command == 'incidents':
        try:
            return run_incidents(ROOT, REPORTS.parent)
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            print('Incident history blocked:', exc, file=sys.stderr)
            return 1
    if args.command == 'faults':
        env = test_environment()
        safe = (local_services(env) and sys.version_info[:2] == (3, 12)
                and not any(p.exists() or p.is_symlink() for p in (ROOT / '.env', ROOT / 'backend' / '.env')))
        output = REPORTS.parent / 'faults' / (dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid4().hex[:8])
        try:
            return run_faults(ROOT, output, args.timeout, env, execute, save, git, safe)
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            print('Fault recovery blocked:', exc, file=sys.stderr)
            return 1
    if args.command == 'race':
        env = test_environment()
        safe = (local_services(env) and sys.version_info[:2] == (3, 12)
                and not any(p.exists() for p in (ROOT / '.env', ROOT / 'backend' / '.env')))
        output = REPORTS.parent / 'races' / (dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid4().hex[:8])
        try:
            return run_race(ROOT, output, args.workers, args.timeout, env, execute, save, git, safe)
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            print('Concurrency blocked:', exc, file=sys.stderr)
            return 1
    if args.command == 'discover':
        env = test_environment()
        safe = (local_services(env) and sys.version_info[:2] == (3, 12)
                and not any(p.exists() for p in (ROOT / '.env', ROOT / 'backend' / '.env')))
        output = REPORTS.parent / 'discovery' / (dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid4().hex[:8])
        try:
            return discover(ROOT, output, args.seed, args.cases, args.timeout, env, execute, save, git, safe)
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            print('Discovery blocked:', exc, file=sys.stderr)
            return 1
    if args.command == 'impact':
        try:
            data = analyze(ROOT, args.base)
            os.umask(0o077)
            output = REPORTS.parent / 'impact' / (dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid4().hex[:8])
            output.mkdir(parents=True, mode=0o700)
            save(output / 'impact.json', data)
            print_impact(data)
            print('Evidence:', output / 'impact.json')
            return 0 if data['status'] == 'PLAN_ONLY' else 1
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            print('Impact blocked:', exc, file=sys.stderr)
            return 1
    if args.command == 'dependencies':
        return dependency_run(ROOT, REPORTS.parent / 'dependencies', args.candidate, execute, save, git, test_environment(), upgrade=args.upgrade)
    if args.command == 'doctor':
        return doctor()
    if args.command == 'verify':
        if not 1 <= args.frontend_timeout <= 3600:
            parser.error('frontend timeout must be 1–3600 seconds')
        return verify(args.audit, args.frontend_timeout, args.frontend_only)
    if args.command == 'repair':
        if args.audit and not args.verify:
            parser.error('--audit requires --verify')
        if args.verify:
            return verify(args.audit, frontend_only=True)
        plan = inventory(ROOT)
        print_plan(plan)
        return 1 if plan['blocked'] else 0
    data = latest()
    if data is None:
        return 1
    if args.command in ('isolate', 'review'):
        if args.command == 'isolate' and not 1 <= args.timeout <= 600:
            parser.error('isolation timeout must be 1–600 seconds')
        run_id = data.get('id', '')
        if not isinstance(run_id, str) or not re.fullmatch(r'\d{8}T\d{6}Z-[0-9a-f]{8}', run_id):
            parser.error('invalid source run ID')
        run = REPORTS / run_id
        if run.is_symlink() or not run.is_dir():
            parser.error('invalid source run directory')
        os.umask(0o077)
        output = run / ('isolation-' + uuid4().hex[:12])
        try:
            if args.command == 'review':
                print_review(load_isolation(run, args.isolation_id, data))
                return 0
            targets = None
            if args.retry:
                targets = retry_plan(ROOT, load_isolation(run, args.retry, data), git('rev-parse', 'HEAD'))
            return isolate(ROOT, data, run, output, args.timeout, test_environment(), execute, save, git, args.all, targets)
        except (OSError, ValueError) as exc:
            print('Isolation blocked:', exc, file=sys.stderr)
            return 1
    if args.command == 'diagnose':
        return diagnose(data)
    show(data)
    return 0 if data['status'] == 'PASS' else 1


if __name__ == '__main__':
    sys.exit(main())
