"""Pure release transaction state reducer. No I/O or deployment authority.

An intent is recorded before a provider write. An acknowledgement records its
observed identity, not successful health verification. Unresolved writes must
be reconciled externally; this reducer never issues a retry.
"""
from dataclasses import dataclass, replace
import re

STEPS = ("staging", "main", "backend", "frontend")
SHA = re.compile(r"[0-9a-f]{40}")


@dataclass(frozen=True)
class Transaction:
    commit: str
    index: int = 0
    phase: str = "READY"
    operation_id: str | None = None
    observed_id: str | None = None

    def __post_init__(self):
        if not SHA.fullmatch(self.commit):
            raise ValueError("Invalid commit")
        if not 0 <= self.index <= len(STEPS):
            raise ValueError("Invalid step index")
        if self.phase not in {"READY", "INTENT", "ACKNOWLEDGED", "COMPLETE"}:
            raise ValueError("Invalid phase")
        if (self.index == len(STEPS)) != (self.phase == "COMPLETE"):
            raise ValueError("Invalid terminal state")
        if self.phase in {"READY", "COMPLETE"}:
            if self.operation_id is not None or self.observed_id is not None:
                raise ValueError("Unexpected operation identity")
        elif self.operation_id != f"{self.commit}:{STEPS[self.index]}":
            raise ValueError("Invalid operation identity")
        if self.phase == "ACKNOWLEDGED":
            if not isinstance(self.observed_id, str) or not self.observed_id.strip():
                raise ValueError("Missing observed identity")
        elif self.observed_id is not None:
            raise ValueError("Unexpected observed identity")

    @property
    def step(self):
        return STEPS[self.index] if self.index < len(STEPS) else None

    @property
    def requires_reconciliation(self):
        return self.phase == "INTENT"


def transition(state, event, *, operation_id=None, observed_id=None):
    """Return an immutable next state; reject out-of-order or duplicate events."""
    if event == "intent" and state.phase == "READY":
        expected = f"{state.commit}:{state.step}"
        if operation_id != expected or observed_id is not None:
            raise ValueError("Unexpected operation identity")
        return replace(state, phase="INTENT", operation_id=operation_id)
    if event == "ack" and state.phase == "INTENT":
        if operation_id != state.operation_id:
            raise ValueError("Acknowledgement identity mismatch")
        return replace(state, phase="ACKNOWLEDGED", observed_id=observed_id)
    if event == "verified" and state.phase == "ACKNOWLEDGED":
        if operation_id != state.operation_id or observed_id != state.observed_id:
            raise ValueError("Verification identity mismatch")
        index = state.index + 1
        return Transaction(state.commit, index,
                           "COMPLETE" if index == len(STEPS) else "READY")
    raise ValueError("Illegal state transition")


def replay(commit, events):
    """Reconstruct state from an ordered journal, without performing writes."""
    state = Transaction(commit)
    for event in events:
        state = transition(state, **event)
    return state
