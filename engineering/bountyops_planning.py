"""Constrained planning for the experimental single-function task engine.

A trusted human/controller defines requirements, allowed scope, test oracles
and budget. An optional untrusted planner may propose ordering and attempt
counts, but cannot add/remove requirements, alter oracles or expand scope.
Natural-language interpretation and LLM calls are not implemented here.
Approval admits a local WorkflowPlan only, never changes Git or production.
"""
from dataclasses import asdict, dataclass
import hashlib
import hmac
import re
import time

from bountyops_authority import canonical
from bountyops_execution import Limits
from bountyops_tasks import Task, WorkflowPlan
from bountyops_verifier import Plan, parse_json

ID = re.compile(r"[a-z][a-z0-9_-]{0,63}")
SHA40 = re.compile(r"[0-9a-f]{40}")
RUN32 = re.compile(r"[0-9a-f]{32}")
APPROVAL_AGE = 900
MAX_DRAFT = 32768
# Risk comes from trusted scope classification, not planner-supplied labels.
RISK = {"pure_python": "EXPERIMENTAL_LOCAL",
        "repository_edit": "REVIEW_REQUIRED", "network": "HIGH",
        "database": "HIGH", "credentials": "HIGH", "deployment": "HIGH"}


@dataclass(frozen=True)
class Requirement:
    requirement_id: str
    description: str
    scope: str
    verification: Plan | None
    dependencies: tuple[str, ...] = ()
    attempt_cap: int = 2

    def __post_init__(self):
        if (type(self.requirement_id) is not str or not ID.fullmatch(self.requirement_id)
                or type(self.description) is not str or not self.description.strip()
                or len(self.description) > 512 or type(self.scope) is not str
                or len(self.scope) > 64 or not self.scope
                or (self.verification is not None and type(self.verification) is not Plan)
                or (self.scope == "pure_python" and type(self.verification) is not Plan)
                or type(self.dependencies) is not tuple
                or any(type(dep) is not str or not ID.fullmatch(dep) for dep in self.dependencies)
                or len(set(self.dependencies)) != len(self.dependencies)
                or type(self.attempt_cap) is not int or not 1 <= self.attempt_cap <= 5):
            raise ValueError("Invalid trusted requirement")


@dataclass(frozen=True)
class Objective:
    base_commit: str
    run_id: str
    goal: str
    requirements: tuple[Requirement, ...]

    def __post_init__(self):
        if (type(self.base_commit) is not str or not SHA40.fullmatch(self.base_commit)
                or type(self.run_id) is not str or not RUN32.fullmatch(self.run_id)
                or type(self.goal) is not str or not self.goal.strip() or len(self.goal) > 2048
                or type(self.requirements) is not tuple or not 1 <= len(self.requirements) <= 32
                or any(type(req) is not Requirement for req in self.requirements)):
            raise ValueError("Invalid trusted objective")
        ids = {req.requirement_id for req in self.requirements}
        if len(ids) != len(self.requirements):
            raise ValueError("Duplicate requirement")
        if any(not set(req.dependencies) <= ids for req in self.requirements):
            raise ValueError("Unknown trusted dependency")
        _order({r.requirement_id: r.dependencies for r in self.requirements})

    @property
    def sha256(self):
        return _digest({"version": 1, "base_commit": self.base_commit, "run_id": self.run_id,
                        "goal": self.goal, "requirements": [
                            {"id": r.requirement_id, "description": r.description, "scope": r.scope,
                             "verification": r.verification.sha256 if r.verification else None,
                             "dependencies": sorted(r.dependencies), "attempt_cap": r.attempt_cap}
                            for r in sorted(self.requirements, key=lambda x: x.requirement_id)]})


@dataclass(frozen=True)
class Budget:
    max_tasks: int = 10
    max_attempts: int = 20
    max_candidate_runs: int = 100
    max_planned_process_seconds: int = 1200

    def __post_init__(self):
        for value, upper in ((self.max_tasks, 32), (self.max_attempts, 160),
                             (self.max_candidate_runs, 2560),
                             (self.max_planned_process_seconds, 30000)):
            if type(value) is not int or not 1 <= value <= upper:
                raise ValueError("Invalid planning budget")


@dataclass(frozen=True)
class Estimate:
    tasks: int
    attempts: int
    candidate_runs: int
    isolation_probes: int
    planned_process_seconds: int
    dependency_depth: int


@dataclass(frozen=True)
class Preview:
    status: str
    reasons: tuple[str, ...] = ()
    risks: tuple[tuple[str, str], ...] = ()
    estimate: Estimate | None = None
    order: tuple[str, ...] = ()
    digest: str = ""
    workflow: WorkflowPlan | None = None
    release_authorized: bool = False


def _digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def _order(graph):
    done = set()
    result = []
    depth = {}
    while len(done) < len(graph):
        ready = sorted(name for name, deps in graph.items()
                       if name not in done and set(deps) <= done)
        if not ready:
            raise ValueError("Cyclic or unknown dependencies")
        for name in ready:
            depth[name] = 1 + max((depth[d] for d in graph[name]), default=0)
            result.append(name)
        done.update(ready)
    return tuple(result), max(depth.values(), default=0)


def default_draft(objective):
    """One task per trusted requirement; no inferred or fabricated requirements."""
    if type(objective) is not Objective:
        raise ValueError("Trusted objective required")
    return canonical({"schema": 1, "tasks": [
        {"requirement_id": r.requirement_id, "depends_on": sorted(r.dependencies),
         "max_attempts": r.attempt_cap}
        for r in sorted(objective.requirements, key=lambda x: x.requirement_id)]})


def _validate_draft(objective, draft):
    if type(draft) is not bytes or not 0 < len(draft) <= MAX_DRAFT:
        raise ValueError("Invalid draft size")
    raw = parse_json(draft)
    if (type(raw) is not dict or set(raw) != {"schema", "tasks"}
            or type(raw["schema"]) is not int or raw["schema"] != 1
            or type(raw["tasks"]) is not list
            or len(raw["tasks"]) != len(objective.requirements)):
        raise ValueError("Invalid draft inventory")
    requirements = {r.requirement_id: r for r in objective.requirements}
    proposals = {}
    for item in raw["tasks"]:
        if type(item) is not dict or set(item) != {"requirement_id", "depends_on", "max_attempts"}:
            raise ValueError("Unrecognized draft fields")
        name, deps, attempts = item["requirement_id"], item["depends_on"], item["max_attempts"]
        if type(name) is not str or name not in requirements or name in proposals:
            raise ValueError("Unknown or duplicate requirement")
        req = requirements[name]
        if (type(deps) is not list or any(type(dep) is not str for dep in deps)
                or len(deps) > len(requirements) or len(set(deps)) != len(deps)
                or not set(req.dependencies) <= set(deps) or not set(deps) <= set(requirements)
                or type(attempts) is not int or not 1 <= attempts <= req.attempt_cap):
            raise ValueError("Draft weakens dependencies or exceeds scope")
        proposals[name] = (tuple(sorted(deps)), attempts)
    return proposals


def preview(objective, budget, draft=None):
    if type(objective) is not Objective or type(budget) is not Budget:
        raise ValueError("Trusted objective and budget required")
    risks = tuple((r.requirement_id, RISK.get(r.scope, "UNKNOWN"))
                  for r in sorted(objective.requirements, key=lambda x: x.requirement_id))
    if any(risk != "EXPERIMENTAL_LOCAL" for _, risk in risks):
        return Preview("BLOCKED", ("Unsupported or higher-risk requirement",), risks)
    try:
        proposals = _validate_draft(objective, default_draft(objective) if draft is None else draft)
        order, depth = _order({name: deps for name, (deps, _) in proposals.items()})
    except (ValueError, TypeError, UnicodeError, RecursionError, OverflowError):
        return Preview("BLOCKED", ("Invalid or incomplete planner draft",), risks)
    requirements = {r.requirement_id: r for r in objective.requirements}
    tasks = tuple(Task(name, requirements[name].description, requirements[name].verification,
                       proposals[name][0], proposals[name][1]) for name in order)
    workflow = WorkflowPlan(objective.base_commit, objective.run_id, tasks)
    attempts = sum(t.max_attempts for t in tasks)
    candidate_runs = sum(t.max_attempts * len(t.verification.cases) for t in tasks)
    probes = attempts + candidate_runs  # one verifier preflight and one per candidate run
    seconds = int((candidate_runs + probes) * Limits().wall_seconds)
    estimate = Estimate(len(tasks), attempts, candidate_runs, probes, seconds, depth)
    reasons = tuple(name for name, value, limit in (
        ("Task budget exceeded", estimate.tasks, budget.max_tasks),
        ("Attempt budget exceeded", attempts, budget.max_attempts),
        ("Candidate execution budget exceeded", candidate_runs, budget.max_candidate_runs),
        ("Planned process-time budget exceeded", seconds, budget.max_planned_process_seconds),
    ) if value > limit)
    if reasons:
        return Preview("BLOCKED", reasons, risks, estimate, order)
    fingerprint = _digest({"version": 1, "objective": objective.sha256,
                           "budget": asdict(budget), "workflow": workflow.sha256,
                           "estimate": asdict(estimate), "risks": risks})
    # The workflow is a preview only; trusted callers must explicitly admit it.
    return Preview("APPROVAL_REQUIRED", (), risks, estimate, order, fingerprint, workflow)


class PlanningAuthority:
    """Trusted approval key; this does not enforce a process-level privilege split."""
    def __init__(self, key):
        if type(key) is not bytes or len(key) < 32:
            raise ValueError("Invalid planning approval key")
        self._key = key

    def _mac(self, payload):
        return hmac.new(self._key, canonical(payload), hashlib.sha256).hexdigest()

    def approve(self, objective, budget, draft, *, reviewed_digest):
        """Call only after trusted human/controller has reviewed the exact preview."""
        result = preview(objective, budget, draft)
        if result.status != "APPROVAL_REQUIRED" or reviewed_digest != result.digest:
            raise ValueError("Plan not eligible or preview changed")
        payload = {"schema": 1, "purpose": "local_task_workflow",
                   "digest": result.digest, "issued_at": int(time.time())}
        return {"payload": payload, "mac": self._mac(payload)}

    def admit(self, objective, budget, draft, approval):
        """Recompile the untrusted draft, verify approval, return exact local graph."""
        result = preview(objective, budget, draft)
        if result.status != "APPROVAL_REQUIRED":
            raise ValueError("Plan blocked")
        try:
            if type(approval) is not dict or set(approval) != {"payload", "mac"}:
                raise ValueError("Missing approval")
            payload, mac = approval["payload"], approval["mac"]
            if (type(payload) is not dict or set(payload) != {"schema","purpose","digest","issued_at"}
                    or type(mac) is not str or not hmac.compare_digest(self._mac(payload), mac)
                    or type(payload["schema"]) is not int or payload["schema"] != 1
                    or payload["purpose"] != "local_task_workflow" or payload["digest"] != result.digest
                    or type(payload["issued_at"]) is not int):
                raise ValueError("Wrong approval")
            now = int(time.time())
            if not 0 <= now - payload["issued_at"] <= APPROVAL_AGE:
                raise ValueError("Expired or future approval")
        except (ValueError, TypeError, OverflowError, UnicodeError, RecursionError) as exc:
            raise ValueError("Plan approval invalid") from exc
        return result.workflow
