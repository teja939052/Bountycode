"""Deterministic, read-only cognitive research baselines.

These are uncalibrated hypotheses, not mastery scores. No database, network,
LLM, reward, or planner writes. Parameters must be fitted on separate data
before any learner-facing use.
"""
from dataclasses import dataclass
from datetime import datetime
from math import exp, isfinite, log, log2
from collections import defaultdict


@dataclass(frozen=True)
class Observation:
    learner: str
    skill: str
    item: str
    version: str
    event: str
    at: datetime
    correct: bool
    family: str | None = None
    assistance: int | None = None

    def __post_init__(self):
        if not all(isinstance(v, str) and v for v in
                   (self.learner, self.skill, self.item, self.version, self.event)):
            raise ValueError("missing identity")
        if self.at.utcoffset() is None or type(self.correct) is not bool:
            raise ValueError("invalid observation")
        if self.family is not None and not self.family.strip():
            raise ValueError("invalid family")
        if self.assistance is not None and (type(self.assistance) is not int or self.assistance < 0):
            raise ValueError("invalid assistance")


@dataclass(frozen=True)
class Parameters:
    prior: float = .25
    learn: float = .12
    guess: float = .2
    slip: float = .1
    pfa_intercept: float = -1.
    pfa_success: float = .35
    pfa_failure: float = -.35
    half_life_days: float = 3.
    half_life_growth: float = .25

    def __post_init__(self):
        if any(not isfinite(x) or not 0 < x < 1 for x in
               (self.prior, self.learn, self.guess, self.slip)):
            raise ValueError("invalid BKT parameters")
        if self.guess + self.slip >= 1:
            raise ValueError("known skill must predict higher success")
        if any(not isfinite(x) for x in (self.pfa_intercept, self.pfa_success,
                                        self.pfa_failure, self.half_life_growth)):
            raise ValueError("invalid coefficients")
        if not isfinite(self.half_life_days) or self.half_life_days <= 0:
            raise ValueError("invalid half life")


def sigmoid(x):
    return 1 / (1 + exp(-max(-60., min(60., x))))


def recall_probability(days, half_life):
    if not isfinite(days) or days < 0 or not isfinite(half_life) or half_life <= 0:
        raise ValueError("invalid recall inputs")
    return 2 ** (-days / half_life)


def review_interval(half_life, target):
    if not isfinite(half_life) or half_life <= 0 or not 0 < target < 1:
        raise ValueError("invalid review interval inputs")
    return -half_life * log2(target)


class Trace:
    def __init__(self, params):
        self.params = params
        self.p = params.prior
        self.successes = 0
        self.failures = 0
        self.families = set()
        self.items = set()
        self.last = None

    def predictions(self, at):
        if self.last is not None and at < self.last:
            raise ValueError("out of order")
        p = self.params
        half = p.half_life_days * 2 ** max(-20, min(20, p.half_life_growth * (self.successes - self.failures)))
        return {
            "bkt": self.p * (1 - p.slip) + (1 - self.p) * p.guess,
            "pfa": sigmoid(p.pfa_intercept + p.pfa_success * self.successes + p.pfa_failure * self.failures),
            # Recall baseline is only defined after prior independent observation.
            "hlr_style": None if self.last is None else recall_probability(
                (at - self.last).total_seconds() / 86400, half),
            "empirical": (self.successes + 1) / (self.successes + self.failures + 2),
        }

    def update(self, row):
        # Missing or delivered assistance cannot be assumed independent.
        if row.assistance != 0:
            return False
        if self.last is not None and row.at < self.last:
            raise ValueError("out of order")
        p = self.params
        a = self.p * ((1-p.slip) if row.correct else p.slip)
        b = (1-self.p) * (p.guess if row.correct else 1-p.guess)
        posterior = a / (a+b)
        self.p = posterior + (1-posterior)*p.learn
        self.successes += int(row.correct)
        self.failures += int(not row.correct)
        self.items.add(row.item)
        if row.family is not None:
            self.families.add(row.family)
        self.last = row.at
        return True


def chronological(rows):
    """Reject conflicting event replays; identical duplicates count once."""
    unique = {}
    for row in rows:
        key = (row.learner, row.event)
        if key in unique and unique[key] != row:
            raise ValueError("conflicting observation identity")
        unique[key] = row
    return sorted(unique.values(), key=lambda x: (x.at, x.learner, x.event))


def replay(rows, params=Parameters(), *, cutoff=None, delayed_days=7):
    """Predict before updating. Same-timestamp events never predict one another.

    cutoff filters evaluation rows only; prior observations remain context.
    Novel family means novel in this observed history, not certified transfer.
    """
    from itertools import groupby
    if delayed_days < 0:
        raise ValueError("invalid delay")
    state = {}
    results = []
    exposed_families = defaultdict(set)
    exposed_items = defaultdict(set)
    for timestamp, batch in groupby(chronological(rows), key=lambda row: row.at):
        pending = []
        for row in batch:
            key = (row.learner, row.skill)
            trace = state.setdefault(key, Trace(params))
            if row.assistance == 0 and (cutoff is None or timestamp >= cutoff):
                days = None if trace.last is None else (timestamp-trace.last).total_seconds()/86400
                results.append({"learner":row.learner,"skill":row.skill,"event":row.event,
                    "correct":row.correct,"predictions":trace.predictions(timestamp),
                    "novel_item":row.item not in exposed_items[row.learner],
                    "novel_observed_family":None if row.family is None else row.family not in exposed_families[row.learner],
                    "delayed":days is not None and days >= delayed_days,
                    "prior_observations":trace.successes+trace.failures})
            pending.append((trace,row))
        for trace,row in pending:
            exposed_items[row.learner].add(row.item)
            if row.family is not None:
                exposed_families[row.learner].add(row.family)
            trace.update(row)
    return results


def metrics(predictions):
    """Proper scores; report sample size and calibration, never just AUC."""
    pairs = list(predictions)
    if not pairs:
        return {"n":0,"brier":None,"log_loss":None,"calibration":[]}
    bins = [[] for _ in range(10)]
    loss = squared = 0.
    for p,y in pairs:
        if not isfinite(p) or not 0 <= p <= 1 or type(y) is not bool:
            raise ValueError("invalid prediction")
        squared += (p-int(y))**2
        clipped = max(1e-12,min(1-1e-12,p))
        loss -= log(clipped if y else 1-clipped)
        bins[min(9,int(p*10))].append((p,y))
    return {"n":len(pairs),"brier":squared/len(pairs),"log_loss":loss/len(pairs),
            "calibration":[{"bin":i,"n":len(b),"predicted":sum(p for p,_ in b)/len(b),
                "observed":sum(y for _,y in b)/len(b)} for i,b in enumerate(bins) if b]}


def report(rows):
    groups = {"all":rows,"delayed":[r for r in rows if r["delayed"]],
              "novel_observed_family":[r for r in rows if r["novel_observed_family"] is True]}
    return {name:{model:metrics((r["predictions"][model],r["correct"]) for r in group
                if r["predictions"][model] is not None)
                for model in ("bkt","pfa","hlr_style","empirical")} for name,group in groups.items()}


def evaluate_holdout(train, test, cutoff, candidates):
    """Select fixed parameter sets using separate learners and pre-cutoff data.

    No optimization on held-out outcomes. Reports model-specific sample counts;
    HLR-style cold starts are absent, so compare matched subsets if ranking it.
    """
    train, test = chronological(train), chronological(test)
    if cutoff.utcoffset() is None or not train or not test:
        raise ValueError("missing split")
    if {r.learner for r in train} & {r.learner for r in test}:
        raise ValueError("learner leakage")
    if any(r.at >= cutoff for r in train):
        raise ValueError("training data crosses cutoff")
    models = ("bkt","pfa","hlr_style","empirical")
    candidates = tuple(candidates)
    if not candidates:
        raise ValueError("no candidate parameters")
    tuning = [(p,report(replay(train,p))["all"]) for p in candidates]
    selected = {}
    results = {}
    for model in models:
        valid = [(p,m[model]["log_loss"]) for p,m in tuning if m[model]["n"]]
        if not valid:
            results[model] = {"status":"insufficient_training_evidence"}
            continue
        chosen = min(valid,key=lambda entry:entry[1])[0]
        selected[model] = chosen.__dict__
        rr = report(replay(test,chosen,cutoff=cutoff))
        results[model] = {group:values[model] for group,values in rr.items()}
    return {"status":"offline_baseline_only","selected":selected,"results":results}
