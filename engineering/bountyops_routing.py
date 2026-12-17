"""Conservative frontend runner routing; never edits application tests or config."""
import re
from bountyops_diagnostics import source_runner

TEST_FILE = re.compile(r'\.(?:test|spec)\.(?:js|mjs|cjs|ts|mts|cts|jsx|tsx)$')
SAFE_PATH = re.compile(r'[A-Za-z0-9_./@-]+')


def inventory(root):
    """Mirror the current Vitest src include; add the existing native proxy script.

    Unknown imports stay with Vitest. Mixed/unsupported imports block routing.
    This is static classification, not a full JS parser or test coverage proof.
    """
    base = root / 'frontend'
    src = base / 'src'
    plan = {'node': [], 'vitest': [], 'blocked': []}
    if not src.is_dir() or src.is_symlink() or base.is_symlink():
        plan['blocked'].append('Missing or symlinked frontend/src')
        return plan
    for path in sorted(src.rglob('*')):
        if path.is_symlink() and path.is_dir():
            plan['blocked'].append(f'Symlinked source directory: {path.relative_to(base)}')
            continue
        if not TEST_FILE.search(path.name):
            continue
        name = path.relative_to(base).as_posix()
        if path.is_symlink() or not path.is_file() or not SAFE_PATH.fullmatch(name):
            plan['blocked'].append(f'Unsupported test path: {name}')
            continue
        runner = source_runner(root, name)
        if runner == 'mixed' or (runner == 'node:test' and path.suffix not in ('.js', '.mjs', '.cjs')):
            plan['blocked'].append(f'Unsupported runner combination: {name}')
        elif runner == 'node:test':
            plan['node'].append(name)
        else:
            plan['vitest'].append(name)
    proxy = base / 'scripts/pages-proxy.test.mjs'
    if proxy.exists() or proxy.is_symlink():
        name = 'scripts/pages-proxy.test.mjs'
        if proxy.is_symlink() or not proxy.is_file() or not proxy.resolve().is_relative_to(base.resolve()) or source_runner(root, name) != 'node:test':
            plan['blocked'].append(f'Unexpected native proxy runner: {name}')
        else:
            plan['node'].append(name)
    if not plan['vitest']:
        plan['blocked'].append('No Vitest suites discovered; refusing empty verification')
    return plan


def vitest_command():
    """Run the installed, lockfile-pinned runner, not the composite npm test script.

    The caller runs inside frontend. Missing dependencies fail closed; no
    npx fallback, network installation or delegation to Node's test runner.
    """
    return ['node', './node_modules/vitest/vitest.mjs', 'run',
            '--maxWorkers=1', '--pool=forks']


def frontend_steps(plan, frontend, timeout):
    """One native process per file; all other src tests remain in Vitest."""
    if plan['blocked']:
        return [('frontend-tests', [], frontend, timeout, False)]
    argv = vitest_command()
    for name in plan['node']:
        if name.startswith('src/'):
            argv.extend(['--exclude', name])
    steps = []
    for i, name in enumerate(plan['node'], 1):
        steps.append((f'frontend-node-{i:03d}', ['node', '--test', '--test-concurrency=1', '--test-reporter=tap', name], frontend, min(timeout, 60), True))
    steps.append(('frontend-tests', argv, frontend, timeout, True))
    return steps


def print_plan(plan):
    print(f"Runner plan: {len(plan['node'])} native files; {len(plan['vitest'])} Vitest candidates")
    for name in plan['node']:
        print('  node:test ->', name)
    for issue in plan['blocked']:
        print('  BLOCKED:', issue)
    print('Vitest uses one forked worker; this is a mitigation, not a confirmed worker-crash fix.')
    print('No source, test assertions, package versions or deployment state are changed.')


def native_summary(raw, name=None):
    """Read Node TAP summary; absence of completed evidence is not a pass."""
    counts = {}
    for key in ('tests', 'pass', 'fail', 'cancelled', 'skipped', 'todo'):
        matches = re.findall(rf'^# {key} (\d+)\s*$', raw, re.M)
        if matches:
            counts[key] = int(matches[-1])
    complete = all(k in counts for k in ('tests', 'pass', 'fail', 'cancelled', 'skipped', 'todo'))
    valid = complete and counts['tests'] == sum(counts[k] for k in ('pass', 'fail', 'cancelled', 'skipped', 'todo'))
    # Node counts a file with no registered tests as one passing file.
    subtests = re.findall(r'^# Subtest: (.+)$', raw, re.M)
    file_only = bool(name and len(subtests) == 1 and (subtests[0] == name or subtests[0].endswith('/' + name)))
    return {'counts': counts, 'complete': bool(valid), 'file_only': file_only,
            'successful': bool(valid and not file_only and counts['pass'] > 0 and all(counts[k] == 0 for k in ('fail', 'cancelled', 'skipped', 'todo')))}


def vitest_summary(raw, expected):
    from bountyops_diagnostics import ANSI
    text = ANSI.sub('', raw)
    files = re.findall(r'^\s*Test Files\s+(\d+) passed\s+\((\d+)\)\s*$', text, re.M)
    tests = re.findall(r'^\s*Tests\s+(\d+) passed\s+\((\d+)\)\s*$', text, re.M)
    return bool(files and tests and int(tests[-1][0]) > 0
                and tests[-1][0] == tests[-1][1]
                and tuple(map(int, files[-1])) == (expected, expected))
