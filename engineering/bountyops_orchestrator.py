"""Local simulation of the release protocol; never calls cloud providers.

The journal is the write-ahead authority for this simulated run. A missing
acknowledgement can only be resolved by an exact observation, not another write.
The simulator is intentionally in-memory; its state is shared across simulated
controller restarts, not machine restarts. Real provider adapters, durable
approval and independent external attestations are separate future work.
"""
from dataclasses import dataclass
from typing import Callable

from bountyops_journal import Journal
from bountyops_transaction import STEPS


@dataclass(frozen=True)
class Operation:
    commit: str
    step: str

    @property
    def key(self):
        return f"{self.commit}:{self.step}"


@dataclass(frozen=True)
class Observation:
    operation: Operation
    identity: str


class SimulatedProvider:
    """One isolated provider namespace per simulated release."""
    def __init__(self):
        self.observations = {}
        self.writes = []
        self.fail_before = set()
        self.fail_after = set()

    def apply(self, operation):
        if operation.key in self.observations:
            raise RuntimeError("Duplicate simulated provider write")
        self.writes.append(operation.key)
        if operation.step in self.fail_before:
            raise ConnectionError("Simulated lost request")
        result = Observation(operation, "sim:" + operation.key)
        self.observations[operation.key] = result
        if operation.step in self.fail_after:
            raise ConnectionError("Simulated lost response")
        return result

    def observe(self, operation):
        return self.observations.get(operation.key)


@dataclass(frozen=True)
class Result:
    status: str
    step: str | None
    events: int


class Orchestrator:
    def __init__(self, journal: Journal, provider: SimulatedProvider,
                 authorize: Callable[[Operation], bool],
                 verify: Callable[[Operation, Observation], bool]):
        if type(provider) is not SimulatedProvider:
            raise TypeError("Only isolated simulated providers supported")
        self.journal = journal
        self.provider = provider
        self.authorize = authorize
        self.verify = verify

    def _result(self, status):
        snapshot = self.journal.snapshot()
        return Result(status, snapshot["state"].step, snapshot["count"])

    @staticmethod
    def _matches(operation, observation):
        return (type(observation) is Observation
                and observation.operation == operation
                and isinstance(observation.identity, str)
                and bool(observation.identity.strip()))

    def advance(self):
        """Advance at most one event/write. Exceptions leave committed intent intact."""
        snapshot = self.journal.snapshot()
        state, count = snapshot["state"], snapshot["count"]
        if state.phase == "COMPLETE":
            return self._result("SIMULATION_COMPLETE")
        operation = Operation(state.commit, state.step)
        if state.phase == "READY":
            if self.authorize(operation) is not True:
                return self._result("AUTHORIZATION_REQUIRED")
            # A competing controller cannot perform the write unless it wins CAS.
            self.journal.append({"event": "intent", "operation_id": operation.key},
                                expected_count=count)
            try:
                observation = self.provider.apply(operation)
            except ConnectionError:
                return self._result("RECONCILIATION_REQUIRED")
            count += 1
        elif state.phase == "INTENT":
            # Absence is not proof that a previous write did not occur.
            observation = self.provider.observe(operation)
        else:
            observation = self.provider.observe(operation)
            if (not self._matches(operation, observation)
                    or observation.identity != state.observed_id):
                return self._result("OBSERVATION_MISMATCH")
            if self.verify(operation, observation) is not True:
                return self._result("VERIFICATION_FAILED")
            self.journal.append({"event": "verified", "operation_id": operation.key,
                                 "observed_id": observation.identity},
                                expected_count=count)
            return self._result("STEP_VERIFIED")
        if not self._matches(operation, observation):
            return self._result("RECONCILIATION_REQUIRED")
        self.journal.append({"event": "ack", "operation_id": operation.key,
                             "observed_id": observation.identity},
                            expected_count=count)
        return self._result("ACKNOWLEDGED")

    def run(self):
        """Bounded simulation; stop immediately on any blocked state."""
        for _ in range(len(STEPS) * 3 + 1):
            result = self.advance()
            if result.status not in {"ACKNOWLEDGED", "STEP_VERIFIED"}:
                return result
        raise RuntimeError("Unexpected transition budget exhaustion")
