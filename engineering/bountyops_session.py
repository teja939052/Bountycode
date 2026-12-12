"""One-shot local application supervisor; no deployment or persistent daemon."""
import asyncio
import getpass
import os
from pathlib import Path
import secrets
import shutil
import signal
import subprocess
import sys
import time
from urllib.parse import quote

from bountyops_gate import dotenv_paths
from bountyops_schema import live_columns
from bountyops_runtime import PORTS, process_identity, audit as runtime_audit
from bountyops_browser import audit as browser_audit
from bountyops_student import audit as student_audit
from bountyops_learning import audit as learning_audit
from bountyops_load import audit as load_audit
from bountyops_sustained import audit as sustained_audit


# Pinned app middleware uses a 60-second IP rate-limit window. Keep the
# browser and student workloads separate without clearing Redis or changing
# any application security settings.
STUDENT_COOLDOWN_SECONDS = 61


class SessionBlocked(ValueError):
    pass


def clean_env():
    return {k: os.environ[k] for k in ('HOME', 'PATH', 'LANG', 'LC_ALL', 'VIRTUAL_ENV') if k in os.environ}


def backend_env(password):
    env = clean_env()
    env.update(APP_ENVIRONMENT='development', AUTH_PROVIDER='legacy', JWT_SECRET=secrets.token_hex(48),
               SUPABASE_DB_URL='postgresql+asyncpg://bountyops_test:' + quote(password, safe='') + '@127.0.0.1:5432/bountycode_test',
               REDIS_URL='redis://127.0.0.1:6379/15',
               CORS_ORIGINS='http://127.0.0.1:4173,http://localhost:4173',
               SENTRY_ENABLED='false', USE_LOCAL_SANDBOX='false', USE_REMOTE_FALLBACKS='false',
               DOCKER_SANDBOX_ENABLED='false', PISTON_API_URL='http://127.0.0.1:1/disabled',
               OPENROUTER_URL='http://127.0.0.1:1/disabled', RABBITMQ_URL='amqp://guest:guest@127.0.0.1:5672/')
    return env


def require_free_ports():
    for port in PORTS.values():
        result = subprocess.run(['ss', '-H', '-ltn', f'sport = :{port}'], capture_output=True, text=True, timeout=5, check=True)
        if result.stdout.strip():
            raise SessionBlocked(f'Port {port} already occupied; stop existing server yourself')


def preflight(root):
    if sys.platform != 'linux' or sys.version_info[:2] != (3,12):
        raise SessionBlocked('Linux/WSL and active Python 3.12 environment required')
    if dotenv_paths(root):
        raise SessionBlocked('Active dotenv files found at application roots; use a clean local workspace')
    node = shutil.which('node')
    if not node:
        raise SessionBlocked('Node.js not available')
    for p in ('backend/app/main.py', 'frontend/node_modules/vite/bin/vite.js', 'frontend/dist/index.html'):
        if not (root/p).is_file():
            raise SessionBlocked('Required existing input missing: '+p)
    require_free_ports()
    return node


def launch(argv, cwd, env, log):
    # No shell, no inherited stdin and no passwords in command arguments.
    with log.open('xb') as handle:
        return subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                                stdout=handle, stderr=subprocess.STDOUT, start_new_session=True)


def stop_owned(proc):
    # Each process was launched in a new session by this invocation only.
    # Do not signal arbitrary listeners discovered through ss.
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    try:
        proc.wait(timeout=8)
    except subprocess.TimeoutExpired:
        pass
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    proc.wait(timeout=5)


def require_owned(root, procs):
    for kind, proc in procs.items():
        if proc.poll() is not None or process_identity(root, kind)['pid'] != proc.pid:
            raise SessionBlocked('Expected owned running listener: '+kind)


def wait_runtime(root, procs, timeout=120):
    deadline = time.monotonic()+timeout
    while time.monotonic() < deadline:
        if any(p.poll() is not None for p in procs.values()):
            raise SessionBlocked('A launched server exited before verification')
        try:
            require_owned(root, procs)
        except (OSError, ValueError, subprocess.SubprocessError):
            time.sleep(.5)
            continue
        report = runtime_audit(root)
        if report['status']=='PASS':
            require_owned(root, procs)
            if all(report['processes'][k]['pid']==p.pid for k,p in procs.items()):
                return report
        time.sleep(.5)
    raise SessionBlocked('Runtime verification deadline exceeded; inspect private server logs')


def student_cooldown(root, procs, label="student"):
    require_owned(root, procs)
    print(f'Rate-limit cooldown: {STUDENT_COOLDOWN_SECONDS}s before {label} checks', flush=True)
    time.sleep(STUDENT_COOLDOWN_SECONDS)
    require_owned(root, procs)


def run(workspace, output, save, with_browser=True, with_student=False, with_learning=False, with_load=False, with_sustained=False, *, db_password=None):
    root = Path(workspace).resolve(strict=True)
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    report = {'schema':'bountyops.session/v1', 'workspace':str(root), 'status':'NOT_VERIFIED',
              'processes':{}, 'issues':[], 'cleanup':{}, 'release_authorized':False,
              'browser_requested':with_browser, 'student_requested':with_student,
              'student_cooldown_seconds':0, 'learning_requested':with_learning, 'load_requested':with_load, 'sustained_requested':with_sustained,
              'limitations':['Existing frontend build; no build or dependency installation.',
                             'Local development auth and test DB only; application may write test data.',
                             'Clean environment, not an OS network or filesystem sandbox.',
                             'Private raw server logs may contain sensitive data; do not share unredacted.',
                             'No guarantee of cleanup after SIGKILL, power loss or escaped descendants.',
                             'Selected HTTP and anonymous browser contracts only.']}
    procs = {}
    password = None
    try:
        node = preflight(root)
        if db_password is None:
            if not sys.stdin.isatty():
                raise SessionBlocked('Interactive terminal required for password input')
            password = getpass.getpass('Local PostgreSQL test password: ')
        else:
            password = db_password
        try:
            # Reuse read-only identity and transaction verification before startup.
            asyncio.run(live_columns(password))
            env = backend_env(password)
        finally:
            if not (with_student or with_learning):
                password = None
        require_free_ports()
        try:
            procs['backend'] = launch([sys.executable,'-m','uvicorn','app.main:app','--host','127.0.0.1','--port','8000'], root/'backend', env, output/'backend.log')
        finally:
            del env
        report['processes']['backend'] = procs['backend'].pid
        procs['frontend'] = launch([node,str(root/'frontend/node_modules/vite/bin/vite.js'),'preview','--host','127.0.0.1','--port','4173','--strictPort'], root/'frontend', clean_env(), output/'frontend.log')
        report['processes'] = {k:p.pid for k,p in procs.items()}
        print('Started owned servers; checking HTTP contracts...', flush=True)
        runtime = wait_runtime(root, procs)
        save(output/'runtime.json',runtime)
        print('Runtime:', runtime['status'], flush=True)
        if with_browser:
            print('Running Chromium route checks...', flush=True)
            browser = browser_audit(root)
            save(output/'browser.json',browser)
            print('Browser:', browser['status'], flush=True)
            if browser['status']!='PASS':
                raise SessionBlocked('Browser verification did not pass')
        if with_student:
            student_cooldown(root, procs)
            report['student_cooldown_seconds'] = STUDENT_COOLDOWN_SECONDS
            student = student_audit(password, lambda: require_owned(root, procs))
            save(output/'student.json', student)
            print('Student journey:', student['status'], flush=True)
            if student['status'] != 'PASS':
                raise SessionBlocked('Student journey did not pass')
        if with_learning:
            student_cooldown(root, procs, "learning")
            learning = learning_audit(password, lambda: require_owned(root, procs))
            save(output/'learning.json', learning)
            print('Learning journey:', learning['status'], flush=True)
            if learning['status'] != 'PASS':
                raise SessionBlocked('Learning journey did not pass; inspect learning.json')
        if with_load:
            student_cooldown(root, procs, 'load')
            load = load_audit(lambda: require_owned(root, procs))
            save(output/'load.json', load)
            print('Load baseline:', load['status'], flush=True)
            if load['status'] != 'PASS':
                raise SessionBlocked('Load baseline did not pass; inspect load.json')
        if with_sustained:
            student_cooldown(root, procs, 'sustained load')
            sustained = sustained_audit(lambda: require_owned(root, procs))
            save(output/'sustained.json', sustained)
            print('Sustained load:', sustained['status'], flush=True)
            if sustained['status'] != 'PASS':
                raise SessionBlocked('Sustained load did not pass; inspect sustained.json')
        require_owned(root, procs)
        report['status'] = 'PASS'
    except KeyboardInterrupt:
        report['status']='INTERRUPTED'
        report['issues'].append('Interrupted by operator')
    except Exception as exc:
        # No raw connection errors, environment values, response bodies or passwords.
        report['issues'].append(str(exc) if type(exc) is SessionBlocked else type(exc).__name__)
    finally:
        password = None
        for kind, proc in reversed(list(procs.items())):
            try:
                stop_owned(proc)
                report['cleanup'][kind]='STOPPED'
            except (OSError, subprocess.SubprocessError, KeyboardInterrupt):
                report['cleanup'][kind]='UNCONFIRMED'
                report['status']='NOT_VERIFIED'
        save(output/'session.json',report)
    return report
