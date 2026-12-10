"""Research-only diagnosis. Likelihoods are hypotheses until calibrated.

The caller supplies a versioned, independently reviewed mapping in production.
This module never certifies mastery or resolves repair missions.
"""
from dataclasses import dataclass
from math import isfinite, log2
from typing import Mapping


@dataclass(frozen=True)
class Component:
    id: str
    prerequisites: tuple[str, ...] = ()


def validate_graph(components):
    components = tuple(components)
    graph = {c.id:c.prerequisites for c in components}
    if len(graph) != len(components) or not all(graph):
        raise ValueError("duplicate or empty component")
    if any(not isinstance(p,str) or p not in graph for deps in graph.values() for p in deps):
        raise ValueError("unknown prerequisite")
    order, visiting, done = [], set(), set()
    def visit(node):
        if node in visiting:
            raise ValueError("cycle")
        if node in done:
            return
        visiting.add(node)
        for p in graph[node]:
            visit(p)
        visiting.remove(node)
        done.add(node)
        order.append(node)
    for node in sorted(graph):
        visit(node)
    return tuple(order)


def _distribution(d, keys):
    if set(d) != set(keys) or any(isinstance(v,bool) or not isinstance(v,(int,float)) or
        not isfinite(v) or not 0 <= v <= 1 for v in d.values()):
        raise ValueError("invalid probability distribution")
    if abs(sum(d.values())-1) > 1e-8:
        raise ValueError("probabilities must sum to one")
    return dict(d)


@dataclass(frozen=True)
class Probe:
    id: str
    family: str
    minutes: int
    likelihoods: Mapping[str, Mapping[str,float]]  # hypothesis -> response -> probability

    def __post_init__(self):
        if not self.id or not self.family or type(self.minutes) is not int or self.minutes < 1:
            raise ValueError("invalid probe")
        if "unknown" not in self.likelihoods or not self.likelihoods:
            raise ValueError("include unknown hypothesis")
        responses = tuple(next(iter(self.likelihoods.values())))
        if len(responses) < 2:
            raise ValueError("need discriminating responses")
        for likelihood in self.likelihoods.values():
            _distribution(likelihood,responses)


def entropy(prior):
    p = _distribution(prior,prior)
    return -sum(v*log2(v) for v in p.values() if v)


def posterior(prior, probe, response):
    p = _distribution(prior,probe.likelihoods)
    if response not in next(iter(probe.likelihoods.values())):
        raise ValueError("unknown response")
    weights = {h:p[h]*probe.likelihoods[h][response] for h in p}
    total = sum(weights.values())
    if total <= 0:
        return None  # impossible under the assumed model: do not invent certainty
    return {h:v/total for h,v in weights.items()}


def information_gain(prior, probe):
    p = _distribution(prior,probe.likelihoods)
    expected = 0.
    for response in next(iter(probe.likelihoods.values())):
        mass = sum(p[h]*probe.likelihoods[h][response] for h in p)
        if mass:
            expected += mass * entropy(posterior(p,probe,response))
    return max(0.,entropy(p)-expected)


def select_probe(prior, probes, *, seen_ids=(), seen_families=(), budget=10):
    """Research ranking over caller-supplied eligible probes; never releases content."""
    if type(budget) is not int or budget < 0:
        raise ValueError("invalid budget")
    seen_ids, seen_families = set(seen_ids), set(seen_families)
    candidates = []
    for p in probes:
        if p.id in seen_ids or p.family in seen_families or p.minutes > budget:
            continue
        gain = information_gain(prior,p)
        if gain > 1e-12:
            candidates.append((gain/p.minutes,p.id,gain))
    if not candidates:
        return None
    rate, pid, gain = sorted(candidates,key=lambda x:(-x[0],x[1]))[0]
    return {"probe_id":pid,"expected_information_bits":gain,"bits_per_minute":rate}


def diagnose(prior, observations, *, minimum_families=2, threshold=.8, margin=.2):
    """Use distinct independent probe families; contradictory evidence remains uncertain.

    Returns model-relative research hypotheses, never an authoritative label.
    observations: (Probe, response), selected by an authorized server adapter.
    """
    if not 0 < threshold < 1 or not 0 <= margin <= 1 or minimum_families < 2:
        raise ValueError("invalid decision threshold")
    p = _distribution(prior,prior)
    if "unknown" not in p:
        raise ValueError("missing unknown")
    families = set()
    for probe,response in observations:
        if probe.family in families:
            continue
        next_p = posterior(p,probe,response)
        if next_p is None:
            return {"status":"model_conflict","candidate":None,"posterior":None,"families":len(families)}
        p = next_p
        families.add(probe.family)
    ranking = sorted(p,key=lambda h:(-p[h],h))
    top = ranking[0]
    runner = p[ranking[1]] if len(ranking)>1 else 0.
    sufficient = len(families)>=minimum_families and top!="unknown" and p[top]>=threshold and p[top]-runner>=margin
    return {"status":"research_candidate" if sufficient else "uncertain",
            "candidate":top if sufficient else None,"posterior":p,"families":len(families)}
