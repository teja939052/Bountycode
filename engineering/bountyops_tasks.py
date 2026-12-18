"""Durable, local engineering-task orchestration (experimental).

A trusted controller supplies an explicit DAG and a proposal callback that must
only produce source text. This module does not plan arbitrary objectives, call
an AI service, modify Git, or deploy. Candidate text is verified through the
Batch 009 verifier; incomplete isolation blocks rather than consumes repair
attempts. The private journal retains proposals and evidence for local audit.
"""
from contextlib import closing
from dataclasses import dataclass, replace
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import sqlite3
import stat

from bountyops_authority import EvidenceAuthority, Subject, Verdict, canonical, STAGES
from bountyops_verifier import Bundle, IndependentVerifier, Plan, MAX_SOURCE, parse_json

ID = re.compile(r"[a-z][a-z0-9_-]{0,63}")
HEX40 = re.compile(r"[0-9a-f]{40}")
HEX32 = re.compile(r"[0-9a-f]{32}")
GENESIS = "0" * 64


def sha(data):
    return hashlib.sha256(data).hexdigest()


@dataclass(frozen=True)
class Task:
    task_id: str
    objective: str
    verification: Plan
    dependencies: tuple[str, ...] = ()
    max_attempts: int = 2

    def __post_init__(self):
        if (type(self.task_id) is not str or not ID.fullmatch(self.task_id)
                or type(self.objective) is not str or not self.objective.strip()
                or len(self.objective) > 512 or type(self.verification) is not Plan
                or type(self.dependencies) is not tuple
                or any(type(d) is not str or not ID.fullmatch(d) for d in self.dependencies)
                or len(set(self.dependencies)) != len(self.dependencies)
                or type(self.max_attempts) is not int or not 1 <= self.max_attempts <= 5):
            raise ValueError("Invalid task specification")


@dataclass(frozen=True)
class WorkflowPlan:
    base_commit: str
    run_id: str
    tasks: tuple[Task, ...]

    def __post_init__(self):
        if (type(self.base_commit) is not str or not HEX40.fullmatch(self.base_commit)
                or type(self.run_id) is not str or not HEX32.fullmatch(self.run_id)
                or type(self.tasks) is not tuple or not 1 <= len(self.tasks) <= 32
                or any(type(t) is not Task for t in self.tasks)):
            raise ValueError("Invalid workflow plan")
        ids = {t.task_id for t in self.tasks}
        if len(ids) != len(self.tasks):
            raise ValueError("Duplicate task identifier")
        if any(not set(t.dependencies) <= ids for t in self.tasks):
            raise ValueError("Unknown dependency")
        resolved = set()
        while len(resolved) < len(ids):
            ready = {t.task_id for t in self.tasks if set(t.dependencies) <= resolved}
            if ready <= resolved:
                raise ValueError("Cyclic dependencies")
            resolved |= ready

    @property
    def sha256(self):
        return sha(canonical({"version": 1, "base_commit": self.base_commit, "run": self.run_id,
                              "tasks": [{"id": t.task_id, "objective": t.objective,
                                         "dependencies": t.dependencies, "attempts": t.max_attempts,
                                         "verification": t.verification.sha256} for t in self.tasks]}))


@dataclass(frozen=True)
class TaskState:
    phase: str = "PENDING"
    attempt: int = 0
    source: str = ""
    last_reason: str = ""


@dataclass(frozen=True)
class Request:
    task_id: str
    objective: str
    attempt: int
    operation_id: str
    previous_source: str
    previous_reason: str


@dataclass(frozen=True)
class Outcome:
    status: str
    task_id: str | None
    events: int
    release_authorized: bool = False


def _operation(plan, task_id, attempt):
    return sha(canonical([plan.sha256, task_id, attempt]))


def _subject(plan, task_id, state):
    # Base commit identifies the engineering context, not candidate Git provenance.
    return Subject(plan.base_commit, sha(state.source.encode()),
                   _operation(plan, task_id, state.attempt)[:32])


def _valid_source(source):
    try:
        return (type(source) is str and bool(source) and "\x00" not in source
                and len(source.encode("utf-8")) <= MAX_SOURCE)
    except UnicodeError:
        return False


def _initial(plan):
    return {t.task_id: TaskState() for t in plan.tasks}


def _transition(plan, states, event):
    if type(event) is not dict:
        raise ValueError("Invalid task event")
    task = next((t for t in plan.tasks if t.task_id == event.get("task")), None)
    if task is None:
        raise ValueError("Unknown task")
    current = states[task.task_id]
    kind = event.get("kind")
    fields = {"kind", "task", "attempt", "operation"}
    extra = {"source"} if kind == "proposal" else {"evidence", "decision"} if kind == "verification" else set()
    if set(event) != fields | extra or type(event["attempt"]) is not int:
        raise ValueError("Malformed task event")
    attempt = current.attempt + 1 if kind == "intent" else current.attempt
    if event["attempt"] != attempt or event["operation"] != _operation(plan, task.task_id, attempt):
        raise ValueError("Task attempt mismatch")
    if kind == "intent":
        # Serialize the workflow: an unresolved task blocks other writes.
        if (current.phase not in ("PENDING", "REPAIR") or attempt > task.max_attempts
                or any(s.phase in ("INTENT", "PROPOSED", "REVIEW", "EXHAUSTED") for s in states.values())
                or any(states[d].phase != "VERIFIED" for d in task.dependencies)):
            raise ValueError("Task not ready")
        updated = replace(current, phase="INTENT", attempt=attempt)
    elif kind == "proposal" and current.phase == "INTENT":
        if not _valid_source(event["source"]):
            raise ValueError("Invalid proposal")
        updated = replace(current, phase="PROPOSED", source=event["source"])
    elif kind == "verification" and current.phase == "PROPOSED":
        evidence = event["evidence"]
        decision = event["decision"]
        if (type(evidence) is not dict or set(evidence) != {"reports", "envelopes"}
                or len(canonical(evidence)) > 262144
                or decision not in ("ACCEPT", "REPAIR", "REVIEW")):
            raise ValueError("Invalid verification record")
        if decision == "ACCEPT":
            updated = replace(current, phase="VERIFIED", last_reason="")
        elif decision == "REPAIR":
            updated = replace(current, phase="REPAIR" if attempt < task.max_attempts else "EXHAUSTED",
                              last_reason="TEST_MISMATCH")
        else:
            updated = replace(current, phase="REVIEW", last_reason="VERIFICATION_UNAVAILABLE")
    else:
        raise ValueError("Illegal task transition")
    return {**states, task.task_id: updated}


class TaskJournal:
    """Trusted private local storage; hash chain detects accidental corruption."""
    def __init__(self, path, plan, key):
        if type(plan) is not WorkflowPlan:
            raise ValueError("Invalid workflow plan")
        self.path = Path(path)
        self.plan = plan
        self._authority = EvidenceAuthority(key)
        self._key_tag = hmac.new(key, ("task-journal:" + plan.sha256).encode(),
                                 hashlib.sha256).hexdigest()
        self._policies = {t.task_id: IndependentVerifier(t.verification, key)
                          for t in plan.tasks}
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        if self.path.parent.stat().st_mode & 0o077:
            raise ValueError("Journal directory must be private")
        fd = os.open(self.path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
        try:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_mode & 0o077 or info.st_uid != os.getuid():
                raise ValueError("Journal must be a private regular file")
        finally:
            os.close(fd)
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("CREATE TABLE IF NOT EXISTS meta (id INTEGER PRIMARY KEY CHECK(id=1), plan TEXT NOT NULL, key_tag TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS events (seq INTEGER PRIMARY KEY, payload BLOB NOT NULL, digest TEXT NOT NULL)")
            db.execute("INSERT OR IGNORE INTO meta VALUES(1,?,?)", (plan.sha256,self._key_tag))
            self._read(db)

    def _connect(self):
        db = sqlite3.connect(self.path, timeout=5)
        db.execute("PRAGMA synchronous=FULL")
        return db

    def _read(self, db):
        if db.execute("SELECT plan,key_tag FROM meta WHERE id=1").fetchone() != (self.plan.sha256,self._key_tag):
            raise ValueError("Workflow identity mismatch")
        states, count, previous = _initial(self.plan), 0, GENESIS
        for seq, payload, recorded in db.execute("SELECT seq,payload,digest FROM events ORDER BY seq"):
            event = parse_json(payload)
            expected = sha(canonical([self.plan.sha256, seq, previous, event]))
            if seq != count + 1 or recorded != expected:
                raise ValueError("Task journal integrity failure")
            if event.get('kind') == 'verification' and event.get('decision') == 'ACCEPT':
                self._validate_accept(states, event, historical=True)
            states = _transition(self.plan, states, event)
            count, previous = seq, recorded
        return states, count, previous

    def _validate_accept(self, states, event, *, historical):
        try:
            task_id = event["task"]
            subject = _subject(self.plan, task_id, states[task_id])
            record = event["evidence"]
            reports = {stage: canonical(data) for stage, data in record["reports"].items()}
            envelopes = tuple(record["envelopes"])
            verifier = self._policies[task_id]
            if historical:
                # Historical acceptance is not fresh release authorization. Replay
                # checks the original MAC/policy at its recorded issuance time.
                stamps = {e["payload"]["issued_at"] for e in envelopes}
                if len(stamps) != 1:
                    raise ValueError("Inconsistent evidence time")
                for stage, data in record["reports"].items():
                    if (data["stage"] != stage or data["status"] != "PASS"
                            or data["policy_sha256"] != verifier._policy
                            or any(data[k] != v for k,v in subject.fields().items())):
                        raise ValueError("Mismatched evidence")
                verdict = self._authority.evaluate(subject, envelopes, reports, now=stamps.pop())
            else:
                bundle = Bundle(subject, tuple(reports.items()), envelopes, Verdict("BLOCKED", ()))
                verdict = verifier.evaluate(subject, bundle)
            if verdict.status != "EVIDENCE_ACCEPTED":
                raise ValueError("Task acceptance requires authenticated evidence")
        except (ValueError, KeyError, TypeError, AttributeError, OverflowError) as exc:
            raise ValueError("Task acceptance requires authenticated evidence") from exc

    def snapshot(self):
        with closing(self._connect()) as db, db:
            db.execute("BEGIN")
            states, count, _ = self._read(db)
            return states, count

    def append(self, event, *, expected_count):
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            states, count, previous = self._read(db)
            if count != expected_count:
                raise ValueError("Stale task controller")
            updated = _transition(self.plan, states, event)
            if event.get("kind") == "verification" and event.get("decision") == "ACCEPT":
                self._validate_accept(states, event, historical=False)
            seq = count + 1
            payload = canonical(event)
            recorded = sha(canonical([self.plan.sha256, seq, previous, event]))
            db.execute("INSERT INTO events VALUES(?,?,?)", (seq, payload, recorded))
        return updated


def _record(bundle):
    if type(bundle) is not Bundle:
        raise ValueError("Invalid verifier result")
    return {"reports": {stage: parse_json(data) for stage, data in bundle.reports},
            "envelopes": list(bundle.envelopes)}


def _repairable(record, task):
    """Only clear contract/test mismatches, not missing isolation or runtime errors."""
    try:
        reports = record["reports"]
        if set(reports) != set(STAGES) or reports["artifact"]["status"] != "PASS":
            return False
        if reports["contracts"]["status"] == "FAIL":
            return True  # Static function contract failed before execution.
        if reports["security"]["status"] != "PASS" or reports["regression"]["status"] != "FAIL":
            return False
        observations = reports["regression"]["detail"]["cases"]
        if [o["id"] for o in observations] != [c.case_id for c in task.verification.cases]:
            return False
        statuses = [o["status"] for o in observations]
        return all(s in ("MATCH", "MISMATCH", "INVALID_OUTPUT") for s in statuses) and any(
            s != "MATCH" for s in statuses)
    except (KeyError, TypeError):
        return False


class TaskEngine:
    def __init__(self, journal, proposer, key, *, enable_experimental_sandbox=False):
        if type(journal) is not TaskJournal or not callable(proposer):
            raise ValueError("Invalid controller configuration")
        if not hmac.compare_digest(journal._key_tag, hmac.new(
                key, ("task-journal:" + journal.plan.sha256).encode(), hashlib.sha256).hexdigest()):
            raise ValueError("Controller key mismatch")
        self.journal = journal
        self.proposer = proposer
        self._verifiers = {t.task_id: IndependentVerifier(
            t.verification, key, enable_experimental_sandbox=enable_experimental_sandbox)
            for t in journal.plan.tasks}

    def advance(self):
        plan = self.journal.plan
        states, count = self.journal.snapshot()
        for task in plan.tasks:
            phase = states[task.task_id].phase
            if phase in ("INTENT", "REVIEW", "EXHAUSTED"):
                return Outcome("ATTEMPTS_EXHAUSTED" if phase == "EXHAUSTED" else "REVIEW_REQUIRED",
                               task.task_id, count)
        proposed = next((t for t in plan.tasks if states[t.task_id].phase == "PROPOSED"), None)
        if proposed is not None:
            task = proposed
            state = states[task.task_id]
            subject = _subject(plan, task.task_id, state)
            verifier = self._verifiers[task.task_id]
            try:
                bundle = verifier.verify(subject, state.source)
                record = _record(bundle)
                valid = bundle.subject == subject
                accepted = valid and verifier.evaluate(subject, bundle).status == "EVIDENCE_ACCEPTED"
                decision = "ACCEPT" if accepted else "REPAIR" if valid and _repairable(record, task) else "REVIEW"
            except Exception:
                record, decision = {"reports": {}, "envelopes": []}, "REVIEW"
            event = {"kind": "verification", "task": task.task_id, "attempt": state.attempt,
                     "operation": _operation(plan, task.task_id, state.attempt),
                     "evidence": record, "decision": decision}
            self.journal.append(event, expected_count=count)
            return Outcome("TASK_VERIFIED" if decision == "ACCEPT" else
                           "REPAIR_READY" if decision == "REPAIR" else "REVIEW_REQUIRED",
                           task.task_id, count + 1)
        task = next((t for t in plan.tasks if states[t.task_id].phase in ("PENDING", "REPAIR")
                     and all(states[d].phase == "VERIFIED" for d in t.dependencies)), None)
        if task is None:
            return Outcome("WORKFLOW_COMPLETE" if all(s.phase == "VERIFIED" for s in states.values())
                           else "REVIEW_REQUIRED", None, count)
        state = states[task.task_id]
        attempt = state.attempt + 1
        operation = _operation(plan, task.task_id, attempt)
        event = {"kind": "intent", "task": task.task_id, "attempt": attempt, "operation": operation}
        self.journal.append(event, expected_count=count)
        try:
            source = self.proposer(Request(task.task_id, task.objective, attempt, operation,
                                           state.source, state.last_reason))
        except Exception:
            return Outcome("REVIEW_REQUIRED", task.task_id, count + 1)
        if not _valid_source(source):
            return Outcome("REVIEW_REQUIRED", task.task_id, count + 1)
        self.journal.append({**event, "kind": "proposal", "source": source}, expected_count=count + 1)
        return Outcome("PROPOSAL_RECORDED", task.task_id, count + 2)

    def run(self):
        for _ in range(sum(t.max_attempts * 3 for t in self.journal.plan.tasks) + 1):
            result = self.advance()
            if result.status not in ("PROPOSAL_RECORDED", "TASK_VERIFIED", "REPAIR_READY"):
                return result
        raise RuntimeError("Workflow transition budget exhausted")
