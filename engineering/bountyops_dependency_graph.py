"""Explain npm lockfile relationships and prepare explicitly requested upgrades.

Paths are shortest observed lockfile chains, not proof of runtime reachability.
"""
from collections import deque
import copy
import re

ROOT_KINDS = ('dependencies', 'devDependencies', 'optionalDependencies', 'peerDependencies')
PACKAGE = r'(?:@[a-z0-9][a-z0-9._-]*/)?[a-z0-9][a-z0-9._-]*'
VERSION = r'(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)'


def resolve(packages, parent, name, peer=False):
    """Model npm ancestor lookup; peers resolve beside/above their consumer."""
    if not re.fullmatch(PACKAGE, name):
        return None
    base = parent
    if peer and base:
        base = base.rsplit('/node_modules/', 1)[0] if '/node_modules/' in base else ''
    while True:
        path = (base + '/' if base else '') + 'node_modules/' + name
        if path in packages:
            return path
        if not base:
            return None
        base = base.rsplit('/node_modules/', 1)[0] if '/node_modules/' in base else ''


def graph_edges(packages):
    edges = {}
    for path, item in packages.items():
        outgoing = []
        for kind in ROOT_KINDS if not path else ('dependencies', 'optionalDependencies', 'peerDependencies'):
            for name, spec in item.get(kind, {}).items():
                target = resolve(packages, path, name, kind == 'peerDependencies')
                if target is not None:
                    outgoing.append({'from': path, 'to': target, 'name': name, 'kind': kind, 'range': spec})
        edges[path] = outgoing
    return edges


def explain_advisories(packages, raw_audit):
    edges = graph_edges(packages)
    # One shortest chain per direct root edge; avoid enumerating exponentially many paths.
    chains = {}
    for first in edges.get('', []):
        visited = {'' , first['to']}
        queue = deque([(first['to'], [first])])
        while queue:
            path, chain = queue.popleft()
            chains.setdefault(path, []).append(chain)
            for edge in edges.get(path, []):
                if edge['to'] not in visited:
                    visited.add(edge['to'])
                    queue.append((edge['to'], chain + [edge]))
    findings = []
    for name, advisory in sorted(raw_audit.get('vulnerabilities', {}).items()):
        nodes = []
        for path in advisory.get('nodes', []):
            observed = chains.get(path, [])
            nodes.append({'path': path, 'version': packages.get(path, {}).get('version'),
                          'chains': observed[:20], 'chain_count': len(observed),
                          'unresolved': not observed})
        findings.append({'package': name, 'severity': advisory.get('severity'),
                         'nodes': nodes, 'range': advisory.get('range'),
                         'fixAvailable': advisory.get('fixAvailable'),
                         'advisories': [{k: v.get(k) for k in ('source', 'range', 'severity', 'url')}
                                        for v in advisory.get('via', []) if isinstance(v, dict)],
                         'via_packages': [v for v in advisory.get('via', []) if isinstance(v, str)]})
    return findings


def requested_manifest(manifest, packages, target):
    match = re.fullmatch(f'({PACKAGE})@({VERSION})', target)
    if not match:
        raise ValueError('Upgrade requires an exact stable registry version: NAME@X.Y.Z')
    name, version = match.groups()
    sections = [k for k in ROOT_KINDS if name in manifest.get(k, {})]
    if len(sections) == 1 and sections[0] in ('dependencies', 'devDependencies'):
        section = sections[0]
    elif not sections:
        # Permit explicit promotion of an existing root-installed peer of a direct dependency.
        # Do not silently add arbitrary new packages or override an exact transitive pin.
        direct = graph_edges(packages)
        owners = [edge for edge in direct.get('', []) if edge['kind'] in ('dependencies', 'devDependencies')
                  and any(p['kind'] == 'peerDependencies' and p['name'] == name and
                          p['to'] == 'node_modules/' + name for p in direct.get(edge['to'], []))]
        if not owners:
            raise ValueError('Upgrade target is neither a direct dependency nor an existing direct peer')
        section = 'dependencies' if any(e['kind'] == 'dependencies' for e in owners) else 'devDependencies'
    else:
        raise ValueError('Ambiguous or unsupported root dependency declaration')
    proposed = copy.deepcopy(manifest)
    proposed.setdefault(section, {})[name] = version
    return proposed, {'name': name, 'version': version, 'section': section, 'peer_promotion': not sections}
