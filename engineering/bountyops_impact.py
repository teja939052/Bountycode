"""Read-only change impact hints. Static imports are not a coverage guarantee."""
import ast
from collections import defaultdict, deque
import hashlib
import os
from pathlib import Path, PurePosixPath
import posixpath
import re
import subprocess

JS = {'.js', '.jsx', '.ts', '.tsx', '.mjs', '.cjs', '.mts', '.cts'}
# Deliberately heuristic: dynamic expressions, bundler plugins and runtime dispatch
# are not modeled. False positive edges only increase test recommendations.
IMPORT = re.compile(r'''(?:\bfrom\s*|\bimport\s*\(\s*|\brequire\s*\(\s*|\bimport\s+)["']([^"'\n]+)["']''')
RISK = {
    'security-auth': r'(^|[/_.-])(auth|authentication|authorization|mfa|oauth|session|security|admin|owner|permission|rbac|csrf|returnto|protectedroute)',
    'payments': r'(^|[/_.-])(payment|razorpay|billing|subscription|webhook|checkout|entitlement)',
    'database': r'(^|[/_.-])(alembic|migration|migrations|schema|database|db|models|supabase)',
    'compiler': r'(^|[/_.-])(compiler|judge|sandbox|runtime|execution|bountyforge)',
    'learning-evidence': r'(^|[/_.-])(learning|mastery|evidence|diagnostic|misconception|assessment|planner|readiness|prerequisite|practice|content|lesson|catalog|retest)',
    'build-release': r'(^|[/_.-])(package(?:-lock)?\.json|requirements[^/]*|pyproject\.toml|uv\.lock|vite[^/]*|tsconfig[^/]*|\.github|\.circleci|docker[^/]*|makefile|render\.yaml|wrangler[^/]*|engineering|deploy[^/]*)',
}


def git_bytes(root, *args):
    return subprocess.check_output(['git', '-c', 'core.quotepath=false', *args], cwd=root, timeout=30)


def paths(raw):
    return [os.fsdecode(x) for x in raw.split(b'\0') if x]


def safe_path(root, name):
    p = PurePosixPath(name)
    if not name or p.is_absolute() or '..' in p.parts or any(ord(c) < 32 or ord(c) == 127 or 0xD800 <= ord(c) <= 0xDFFF for c in name):
        raise ValueError('Unsupported repository path')
    current = root
    for part in p.parts:
        current = current / part
        if current.is_symlink():
            raise ValueError('Symlinked repository path: ' + name)
    return current


def snapshot(root, base):
    # Resolve the ref first: no option injection or ambiguous pathspecs.
    if not base or base.startswith('-'):
        raise ValueError('Invalid comparison ref')
    sha = git_bytes(root, 'rev-parse', '--verify', base + '^{commit}').decode().strip()
    head = git_bytes(root, 'rev-parse', 'HEAD').decode().strip()
    # Union committed-to-base, index, worktree and untracked paths. Renames are
    # represented as delete/add so both old and new import edges can be considered.
    groups = [
        paths(git_bytes(root, 'diff', '--no-renames', '--name-only', '-z', sha, 'HEAD', '--')),
        paths(git_bytes(root, 'diff', '--no-renames', '--cached', '--name-only', '-z', 'HEAD', '--')),
        paths(git_bytes(root, 'diff', '--no-renames', '--name-only', '-z', '--')),
        paths(git_bytes(root, 'ls-files', '--others', '--exclude-standard', '-z')),
    ]
    changed = sorted(set().union(*map(set, groups)))
    if len(changed) > 20000:
        raise ValueError('Too many changed paths for bounded impact scan')
    entries = []
    for name in changed:
        try:
            p = safe_path(root, name)
            if not p.exists():
                state, digest = 'absent', None
            elif not p.is_file() or p.stat().st_size > 64 * 1024 * 1024:
                state, digest = 'unsupported', None
            else:
                with p.open('rb') as f:
                    digest = hashlib.file_digest(f, 'sha256').hexdigest()
                state = 'present'
        except (OSError, ValueError):
            state, digest = 'unsupported', None
        entries.append({'path': name, 'state': state, 'sha256': digest})
    return {'base': sha, 'head': head, 'changes': entries}


def js_targets(name, source, universe):
    result = set()
    for spec in IMPORT.findall(source):
        if spec.startswith('.'):
            stem = posixpath.normpath(posixpath.join(posixpath.dirname(name), spec))
        elif spec.startswith('@/'):
            stem = 'frontend/src/' + spec[2:]
        else:
            continue
        candidates = {stem}
        suffix = PurePosixPath(stem).suffix
        for ext in JS:
            candidates.add(stem + ext)
            candidates.add(stem + '/index' + ext)
            if suffix in JS:
                candidates.add(stem[:-len(suffix)] + ext)
        result.update(candidates & universe)
    return result


def py_targets(name, source, universe):
    tree = ast.parse(source)
    result = set()
    def add(module):
        if not module:
            return
        parts = module.split('.')
        for i in range(1, len(parts) + 1):
            stem = 'backend/' + '/'.join(parts[:i])
            result.update({stem + '.py', stem + '/__init__.py'} & universe)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                package = name.removeprefix('backend/').split('/')[:-1]
                if node.level > len(package):
                    continue
                prefix = package[:len(package) - node.level + 1]
                module = '.'.join(prefix + ([node.module] if node.module else []))
            else:
                module = node.module or ''
            add(module)
            for alias in node.names:
                add('.'.join(filter(None, (module, alias.name))))
    return result


def source_path(name):
    return ((name.startswith('frontend/') and PurePosixPath(name).suffix in JS)
            or (name.startswith('backend/') and name.endswith('.py')))


def graph(root, names, deleted=()):
    universe = set(names) | set(deleted)
    reverse = defaultdict(set)
    issues = []
    sources = sorted(n for n in names if source_path(n))
    if len(sources) > 20000:
        raise ValueError('Too many source files for bounded graph scan')
    budget = 128 * 1024 * 1024
    for name in sources:
        try:
            p = safe_path(root, name)
            if not p.exists():
                continue
            size = p.stat().st_size
            if not p.is_file() or size > 2 * 1024 * 1024 or size > budget:
                raise ValueError('Source scan size limit')
            budget -= size
            source = p.read_text(encoding='utf-8')
            targets = (py_targets(name, source, universe) if name.endswith('.py')
                       else js_targets(name, source, universe))
            for target in targets:
                if target != name:
                    reverse[target].add(name)
        except (OSError, ValueError, SyntaxError, RecursionError) as exc:
            issues.append({'path': name, 'reason': type(exc).__name__})
    return reverse, issues


def reachable(reverse, seeds):
    # Multi-source BFS: one shortest explanation per affected path, cycle safe.
    parents = {name: None for name in sorted(seeds)}
    queue = deque(parents)
    while queue:
        name = queue.popleft()
        for dependent in sorted(reverse.get(name, ())):
            if dependent not in parents:
                parents[dependent] = name
                queue.append(dependent)
    return parents


def chain(parents, name):
    result = [name]
    while parents[result[-1]] is not None:
        result.append(parents[result[-1]])
    return list(reversed(result))


def test_path(name):
    return ((name.startswith('frontend/') and re.search(r'\.(test|spec)\.(js|jsx|ts|tsx|mjs|cjs|mts|cts)$', name))
            or (name.startswith('backend/tests/') and PurePosixPath(name).name.startswith('test_') and name.endswith('.py')))


def analyze(root, base='HEAD'):
    before = snapshot(root, base)
    names = sorted(set(paths(git_bytes(root, 'ls-files', '--cached', '--others', '--exclude-standard', '-z'))))
    changes = before['changes']
    seeds = {c['path'] for c in changes}
    deleted = {c['path'] for c in changes if c['state'] == 'absent'}
    reverse, issues = graph(root, names, deleted)
    parents = reachable(reverse, seeds)
    tests = []
    for name in sorted(parents):
        if test_path(name) and name in names and name not in deleted:
            tests.append({'path': name, 'chain': chain(parents, name)})
    risks = {label: sorted(n for n in parents if re.search(pattern, n, re.I))
             for label, pattern in RISK.items()}
    risks = {label: matches for label, matches in risks.items() if matches}
    unknown = sorted(n for n in seeds if not source_path(n))
    # Recheck changed files and Git refs; not a complete immutable source snapshot.
    stable = before == snapshot(root, base)
    return {**before, 'status': 'PLAN_ONLY' if stable else 'STALE',
            'stable_changed_paths': stable, 'affected_paths': sorted(parents),
            'priority_tests': tests, 'risk_domains': risks, 'scan_issues': issues,
            'non_source_changes': unknown, 'graph_edges': sum(map(len, reverse.values())),
            'full_verification_required': True,
            'limitations': ['Static imports only; dynamic dispatch, aliases beyond @/, assets, data and runtime dependencies may be missed.',
                            'Changed-file hashes are not a full source or dependency snapshot.',
                            'Recommendations never authorize skipping tests or releasing.']}


def print_impact(data):
    print('Impact status:', data['status'])
    print('Comparison:', data['base'][:12], '->', data['head'][:12], '+ local changes')
    print('Changed paths:', len(data['changes']), '| affected paths:', len(data['affected_paths']), '| static edges:', data['graph_edges'])
    for label, matches in data['risk_domains'].items():
        print(f'  Risk domain {label}: {len(matches)} paths')
    print('Priority tests:', len(data['priority_tests']))
    for test in data['priority_tests'][:40]:
        print('  ' + ' -> '.join(test['chain']))
    if len(data['priority_tests']) > 40:
        print('  Additional recommendations in JSON evidence.')
    print('Scan issues:', len(data['scan_issues']), '| non-source changes:', len(data['non_source_changes']))
    print('Full verification remains required. No application edits or tests executed.')
