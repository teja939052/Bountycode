"""Bounded anonymous browser smoke, gated by local runtime identity checks."""
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
from bountyops_runtime import audit as runtime_audit, inputs

ROUTES = ('/', '/login', '/register', '/forgot-password', '/pricing', '/terms', '/privacy', '/demo/journey', '/dashboard', '/admin', '/compiler', '/prepare', '/question-bank', '/security/mfa', '/onboarding')
COUNTERS = ('pageErrors','consoleErrors','unexpectedHttp','localRequestFailures','blockedLocal','blockedExternal','expectedAuth')


def valid_results(data):
    if not isinstance(data, dict) or data.get('schema') != 'bountyops.browser-worker/v1':
        return False
    rows = data.get('results')
    if not isinstance(rows, list) or len(rows) != len(ROUTES):
        return False
    return all(isinstance(row,dict) and row.get('route') == route and
               row.get('finalPath') == ('/login' if i>=7 else route) and
               row.get('rendered') is True and row.get('status') == 'PASS' and not row.get('error') and
               all(type(row.get(k)) is int and row[k]>=0 for k in COUNTERS) and
               all(row[k]==0 for k in COUNTERS[:5])
               for i,(route,row) in enumerate(zip(ROUTES,rows)))


def worker(tools):
    node = shutil.which('node')
    if not node or not (tools/'node_modules/playwright/package.json').is_file():
        raise ValueError('Existing Node/Playwright installation required')
    env = {k:os.environ[k] for k in ('HOME','PATH','LANG','LC_ALL','DISPLAY','XDG_RUNTIME_DIR') if k in os.environ}
    with subprocess.Popen([node,str(Path(__file__).with_suffix('.mjs')),str(tools)], cwd=tools,
                          env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True) as proc:
        try:
            out, _ = proc.communicate(timeout=750)
        except (subprocess.TimeoutExpired,KeyboardInterrupt):
            os.killpg(proc.pid,signal.SIGKILL)
            proc.communicate()
            raise
        if proc.returncode or len(out)>100000:
            raise ValueError('Browser worker unsuccessful')
    return json.loads(out)


def audit(workspace):
    root=Path(workspace).resolve(strict=True)
    report={'schema':'bountyops.browser/v1','workspace':str(root),'status':'NOT_VERIFIED','results':[], 'issues':[], 'release_authorized':False,
            'limitations':['Anonymous route smoke only; no authenticated student workflows or visual assertions.', 'Service workers blocked; external requests and WebSockets blocked by Playwright, not an OS network sandbox.', 'Local HTTP activity can update normal logs/counters; DNT and GPC requested.','No automatic server start or stop.']}
    try:
        before=runtime_audit(root)
        if before['status']!='PASS':
            raise ValueError('Runtime inspection did not pass')
        snapshot={kind:inputs(root,kind) for kind in ('backend','frontend')}
        data=worker(Path.home()/'.bountyops/browser-tools')
        if isinstance(data,dict) and isinstance(data.get('results'),list):
            report['results']=data['results']
        after=runtime_audit(root)
        if (after['status']!='PASS' or before['processes']!=after['processes'] or before['index_sha256']!=after['index_sha256'] or snapshot!={kind:inputs(root,kind) for kind in snapshot}):
            raise ValueError('Runtime or source changed during browser inspection')
        if not valid_results(data):
            raise ValueError('Browser route contracts did not all pass')
        report['status']='PASS'
    except (OSError,ValueError,KeyError,subprocess.SubprocessError) as exc:
        report['issues'].append(str(exc) if type(exc) is ValueError else type(exc).__name__)
    return report
