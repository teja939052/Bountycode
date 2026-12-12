"""Bounded static service interface audit. Findings are review evidence, not repairs."""
import ast
import hashlib
import os
from pathlib import Path

MAX_FILE = 4 * 1024 * 1024
MAX_TOTAL = 128 * 1024 * 1024
MAX_FILES = 5000
CONTRACTS = {
    ('app.services.circuit_breaker', 'ai_breaker'): {'state', 'allow_request', 'record_failure', 'record_success'},
    ('app.services.circuit_breaker', 'compiler_breaker'): {'state', 'allow_request', 'record_failure', 'record_success'},
    ('app.services.request_metrics', 'metrics'): {'snapshot', 'record', 'record_ai_call'},
}


def bindings(tree):
    """Only direct module bindings; conditional and dynamic bindings are not modeled."""
    result = {}
    for node in tree.body:
        pairs = []
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            pairs = [(node.name, type(node).__name__, node)]
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            if node.value is not None:
                pairs = [(t.id, 'assignment', node.value) for t in targets if isinstance(t, ast.Name)]
        for name, kind, value in pairs:
            result.setdefault(name, []).append((kind, value, node.lineno))
    return result


def finding(path, line, rule, symbol, **extra):
    return dict(path=path, line=line, rule=rule, symbol=symbol, **extra)


def inspect_module(path, module, tree, index):
    results = []
    own = index[module]
    for name, entries in own.items():
        if len(entries) > 1 and entries[-1][0] in {'FunctionDef', 'AsyncFunctionDef', 'ClassDef'}:
            # Overloads and intentional redefinitions may be legitimate.
            results.append(finding(path, entries[-1][2], 'REDEFINITION', name,
                                   previous_lines=[x[2] for x in entries[:-1]]))
    for (mod, name), members in CONTRACTS.items():
        if mod != module:
            continue
        entries = own.get(name, [])
        if not entries:
            results.append(finding(path, 1, 'REQUIRED_EXPORT_MISSING', name))
        elif entries[-1][0] in {'FunctionDef', 'AsyncFunctionDef'}:
            results.append(finding(path, entries[-1][2], 'SERVICE_OBJECT_IS_FUNCTION', name,
                                   expected_members=sorted(members)))
    # Deliberately restrict keyword checks to direct top-level from-imports and
    # explicitly named service functions. No inference about **kwargs or decorators.
    imports = {}
    for node in tree.body:
        if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module in index:
            for alias in node.names:
                imports[alias.asname or alias.name] = (node.module, alias.name)
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name):
            continue
        target = imports.get(node.func.id)
        if target != ('app.services.analytics_service', 'refresh_rollups'):
            continue
        defs = index[target[0]].get(target[1], [])
        if not defs or defs[-1][0] not in {'FunctionDef', 'AsyncFunctionDef'}:
            continue
        fn = defs[-1][1]
        if fn.decorator_list or fn.args.kwarg or any(k.arg is None for k in node.keywords):
            continue
        allowed = {a.arg for a in fn.args.args + fn.args.kwonlyargs}
        for keyword in node.keywords:
            if keyword.arg not in allowed:
                results.append(finding(path, node.lineno, 'UNSUPPORTED_KEYWORD', node.func.id,
                                       keyword=keyword.arg, target='.'.join(target)))
    return results


def audit(root):
    root = Path(root).resolve()
    base = root / 'backend' / 'app'
    if (root / 'backend').is_symlink() or base.is_symlink() or not base.is_dir():
        raise ValueError('Expected a local backend/app source tree')
    records, issues, trees, index = [], [], {}, {}
    total = 0
    for directory, dirs, files in os.walk(base, followlinks=False):
        dirs.sort()
        for name in dirs[:]:
            p = Path(directory) / name
            if p.is_symlink():
                issues.append({'path': str(p.relative_to(root)), 'kind': 'SYMLINK_DIRECTORY'})
                dirs.remove(name)
            elif name == '__pycache__':
                dirs.remove(name)
        for name in sorted(files):
            if not name.endswith('.py'):
                continue
            p = Path(directory) / name
            rel = p.relative_to(root).as_posix()
            if len(records) + len(issues) >= MAX_FILES:
                raise ValueError('Source inventory exceeds scan bound')
            try:
                if p.is_symlink() or not p.is_file() or p.stat().st_size > MAX_FILE:
                    raise ValueError('Unsupported source file')
                with p.open('rb') as stream:
                    raw = stream.read(MAX_FILE + 1)
                total += len(raw)
                if len(raw) > MAX_FILE or total > MAX_TOTAL:
                    raise OverflowError('Source bytes exceed scan bound')
                # Parsing bytes honors BOM and Python encoding cookies.
                tree = ast.parse(raw, filename=rel)
            except (OSError, ValueError, SyntaxError, UnicodeError) as exc:
                issues.append({'path': rel, 'kind': type(exc).__name__, 'line': getattr(exc, 'lineno', None)})
                continue
            mod = '.'.join(p.relative_to(root / 'backend').with_suffix('').parts)
            if mod.endswith('.__init__'):
                mod = mod[:-9]
            if mod in index:
                issues.append({'path': rel, 'kind': 'AMBIGUOUS_MODULE'})
                continue
            trees[mod] = (rel, tree)
            index[mod] = bindings(tree)
            records.append({'path': rel, 'sha256': hashlib.sha256(raw).hexdigest()})
    findings = []
    for module, (path, tree) in trees.items():
        findings.extend(inspect_module(path, module, tree, index))
    for mod in sorted({mod for mod, _ in CONTRACTS} - set(index)):
        issues.append({'path': mod.replace('.', '/') + '.py', 'kind': 'CONTRACT_MODULE_MISSING'})
    # Detect source edits while the scan ran, not an immutable execution proof.
    for rec in records:
        p = root / rec['path']
        try:
            if p.is_symlink() or not p.is_file() or p.stat().st_size > MAX_FILE:
                raise OSError('Source changed')
            with p.open('rb') as stream:
                current = stream.read(MAX_FILE + 1)
            if hashlib.sha256(current).hexdigest() != rec['sha256']:
                raise OSError('Source changed')
        except OSError:
            issues.append({'path': rec['path'], 'kind': 'SOURCE_CHANGED'})
    return {'schema': 'bountyops.interfaces/v1', 'workspace': str(root),
            'status': 'INCOMPLETE' if issues else 'REVIEW_REQUIRED' if findings else 'NO_FINDINGS',
            'files_scanned': len(records), 'files': records, 'findings': findings, 'issues': issues,
            'release_authorized': False,
            'limitations': ['Direct module bindings only; no dynamic type inference.',
                            'Keyword check restricted to known refresh_rollups import; local shadowing may yield false positives.',
                            'Not a complete runtime or schema compatibility check.']}
