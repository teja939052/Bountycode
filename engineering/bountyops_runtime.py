"""Read-only local runtime inspection; never start, stop or signal processes."""
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import subprocess

MAX_BODY = 1024 * 1024
PORTS = {'backend': 8000, 'frontend': 4173}


def listener_pid(output, port):
    # Require precisely one IPv4 loopback listener owned by one visible process.
    rows = [line for line in output.splitlines() if line.startswith('LISTEN')]
    if len(rows) != 1:
        raise ValueError('Expected one listening socket')
    fields = rows[0].split()
    if len(fields) < 6 or fields[3] != f'127.0.0.1:{port}':
        raise ValueError('Expected loopback-only listener')
    pids = set(re.findall(r'\bpid=(\d+)', rows[0]))
    if len(pids) != 1:
        raise ValueError('Expected one visible owner PID')
    return int(pids.pop())


def process_identity(root, kind):
    port = PORTS[kind]
    result = subprocess.run(['ss', '-H', '-ltnp', f'sport = :{port}'],
                            capture_output=True, text=True, timeout=5, check=True)
    pid = listener_pid(result.stdout, port)
    proc = Path('/proc') / str(pid)
    cwd = (proc / 'cwd').resolve(strict=True)
    if cwd != root / kind or proc.stat().st_uid != os.getuid():
        raise ValueError('Listener not owned by expected workspace/user')
    argv = (proc / 'cmdline').read_bytes().split(b'\0')
    if kind == 'backend':
        valid = b'uvicorn' in argv and b'app.main:app' in argv
        valid = valid or (Path(os.fsdecode(argv[0])).name == 'uvicorn' and b'app.main:app' in argv)
    else:
        valid = b'preview' in argv and any(Path(os.fsdecode(a)).name in ('vite', 'vite.js') for a in argv)
    if not valid:
        raise ValueError('Unexpected listener command')
    # /proc stat field 22 = starttime in ticks since boot. comm may contain spaces.
    tail = (proc / 'stat').read_text().rsplit(')', 1)[1].split()
    ticks = int(tail[19])
    boot = next(int(line.split()[1]) for line in Path('/proc/stat').read_text().splitlines() if line.startswith('btime '))
    return {'pid': pid, 'start_ticks': ticks, 'started_epoch': boot + ticks / os.sysconf('SC_CLK_TCK')}


def inputs(root, kind):
    base = root / kind
    tree = base / ('app' if kind == 'backend' else 'src')
    if not tree.is_dir() or tree.is_symlink():
        raise ValueError('Missing source tree')
    paths = []
    for current, dirs, files in os.walk(tree, followlinks=False):
        if any((Path(current)/d).is_symlink() for d in dirs):
            raise ValueError('Symlinked source directory')
        for name in files:
            p = Path(current) / name
            if '__pycache__' in p.parts or name.endswith(('.pyc', '.pyo')):
                continue
            paths.append(p)
    if kind == 'frontend':
        paths.extend(base / name for name in ('package.json', 'package-lock.json', 'vite.config.js', 'index.html'))
    if not paths or len(paths) > 20000:
        raise ValueError('Invalid source inventory size')
    result = {}
    for p in paths:
        if p.is_symlink() or not p.is_file():
            raise ValueError('Nonregular source')
        s = p.stat()
        result[str(p.relative_to(root))] = (s.st_mtime_ns, s.st_size, s.st_ino)
    return result


def http_get(port, path):
    # Fixed address, no environment proxies, no redirect following, no credentials.
    conn = http.client.HTTPConnection('127.0.0.1', port, timeout=10)
    try:
        conn.request('GET', path, headers={'Accept': '*/*', 'Connection': 'close'})
        r = conn.getresponse()
        body = r.read(MAX_BODY + 1)
        if len(body) > MAX_BODY:
            raise ValueError('Response too large')
        return r.status, r.getheader('Content-Type', ''), body
    finally:
        conn.close()


def check_response(name, status, content_type, body, expected_index=None):
    if name == 'frontend-index':
        return status == 200 and 'text/html' in content_type.lower() and body == expected_index
    if 'application/json' not in content_type.lower():
        return False
    try:
        data = json.loads(body)
        if not isinstance(data, dict):
            return False
        if name == 'readiness':
            return status == 200 and data.get('ready') is True
        if name == 'health':
            return (status == 200 and data.get('status') == 'healthy'
                    and data.get('database') == 'connected'
                    and data['cache']['status'] == 'connected'
                    and data['cache']['stats']['redis']['connected'] is True
                    and all(data['circuit_breakers'][k]['is_open'] is False for k in ('ai', 'compiler'))
                    and data['metrics']['scope'] == 'process'
                    and data['metrics']['persistent'] is False
                    and isinstance(data['metrics']['services'], dict)
                    and type(data['metrics']['failures']) is int)
        if name in ('direct-auth', 'proxy-auth'):
            return status == 401 and data.get('success') is False and data['error']['code'] == 401
    except (ValueError, TypeError, KeyError):
        return False
    return False


def audit(workspace):
    root = Path(workspace).resolve(strict=True)
    issues, checks, processes, inventories = [], [], {}, {}
    report = {'schema': 'bountyops.runtime/v1', 'workspace': str(root), 'processes': processes,
              'checks': checks, 'issues': issues, 'release_authorized': False}
    try:
        for kind in PORTS:
            processes[kind] = process_identity(root, kind)
            inventories[kind] = inputs(root, kind)
        index = root / 'frontend/dist/index.html'
        if index.is_symlink() or not index.is_file() or index.stat().st_size > MAX_BODY:
            raise ValueError('Invalid build index')
        expected = index.read_bytes()
        index_time = index.stat().st_mtime_ns
        report['index_sha256'] = hashlib.sha256(expected).hexdigest()
        for kind, cutoff in [('backend', int((processes['backend']['started_epoch'] + 2) * 1e9)), ('frontend', index_time)]:
            newer = sorted(p for p, meta in inventories[kind].items() if meta[0] > cutoff)
            report[kind + '_newer_sources'] = newer
            if newer:
                issues.append(kind + ' sources newer than process/build; refresh required')
        if not issues:
            for name, port, path in [('readiness',8000,'/health/ready'), ('health',8000,'/health'),
                                     ('direct-auth',8000,'/api/v1/auth/me'), ('proxy-auth',4173,'/api/v1/auth/me'),
                                     ('frontend-index',4173,'/')]:
                try:
                    status, ctype, body = http_get(port, path)
                    checks.append({'name': name, 'http_status': status,
                                   'pass': check_response(name,status,ctype,body,expected)})
                except (OSError, ValueError, http.client.HTTPException) as exc:
                    checks.append({'name': name, 'pass': False, 'error_type': type(exc).__name__})
        for kind in PORTS:
            if process_identity(root, kind) != processes[kind] or inputs(root, kind) != inventories[kind]:
                issues.append(kind + ' process or source inventory changed during inspection')
        if index.read_bytes() != expected or index.stat().st_mtime_ns != index_time:
            issues.append('Build index changed during inspection')
    except (OSError, ValueError, IndexError, StopIteration, subprocess.SubprocessError) as exc:
        issues.append('Inspection blocked: ' + type(exc).__name__ + (': ' + str(exc) if type(exc) is ValueError else ''))
    report['status'] = 'PASS' if not issues and len(checks) == 5 and all(c['pass'] for c in checks) else 'NOT_VERIFIED'
    report['limitations'] = ['Existing Linux/WSL servers only; no lifecycle control.',
        'Timestamp and process checks are heuristics, not immutable source/build attestation.',
        'Only selected HTTP contracts; no authenticated journeys, provider calls, background worker health or full browser verification.',
        'HTTP GET requests may update normal server logs/counters. No response bodies or command arguments retained.']
    return report
