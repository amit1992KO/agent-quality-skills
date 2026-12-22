"""Replay one fictional library review against a deterministic, in-memory host."""

from collections.abc import Callable
from dataclasses import dataclass, replace
from threading import Lock
from typing import Literal

type Outcome = Literal["confirmed", "timed-out", "unknown"]


@dataclass(frozen=True)
class Scope:
    project: str
    purpose: str
    work: str


@dataclass(frozen=True)
class Checkpoint:
    cursor: str
    workflow_revision: str
    knowledge_snapshot: str
    evaluator_version: str
    budget: int
    pending_outcomes: tuple[str, ...] = ()


@dataclass(frozen=True)
class Approval:
    revision: str
    person: str
    service: str
    tools: tuple[str, ...]
    cost_limit: int
    expires: int
    attempts: int


@dataclass(frozen=True)
class Action:
    person: str
    service: str
    tool: str
    cost: int
    environment: str = "fixture"
    redacted: bool = True


@dataclass(frozen=True)
class Schedule:
    scope: Scope
    scheduler: str
    next_run: int


@dataclass
class FakeClock:
    now: int


@dataclass(frozen=True)
class Receipt:
    scope: Scope
    attempt: int
    outcome: Literal["confirmed", "timed-out"]


@dataclass(frozen=True)
class Cycle:
    schedule: Schedule
    checkpoint: Checkpoint
    approval: Approval
    initial: Checkpoint
    status: str = "enrolled"
    attempts: int = 0
    proof: tuple[Receipt, ...] = ()
    feedback: tuple[tuple[str, str], ...] = ()
    spent: int = 0
    action: Action | None = None
    retry_at: int | None = None


class FakeStore:
    """The atomic write boundary shared by resumed hosts and concurrent wakes."""

    def __init__(
        self,
        interrupt: Callable[[str, Literal["before", "after"]], None] | None = None,
        *,
        outcomes: tuple[Outcome, ...] = ("confirmed",),
    ) -> None:
        self._cycles: dict[Scope, Cycle] = {}
        self._receipts: dict[tuple[Scope, int], Receipt] = {}
        self._lock = Lock()
        self._interrupt = interrupt
        self._outcomes = outcomes

    def state(self, scope: Scope) -> Cycle | None:
        return self._cycles.get(scope)

    def write(self, stage: str, cycle: Cycle) -> None:
        if self._interrupt:
            self._interrupt(stage, "before")
        self._cycles[cycle.schedule.scope] = cycle
        if self._interrupt:
            self._interrupt(stage, "after")

    def write_receipt(self, receipt: Receipt) -> None:
        if self._interrupt:
            self._interrupt("external", "before")
        key = (receipt.scope, receipt.attempt)
        if key in self._receipts:
            raise AssertionError("The fake external operation ran twice")
        self._receipts[key] = receipt
        if self._interrupt:
            self._interrupt("external", "after")


class FakeHost:
    def __init__(
        self,
        store: FakeStore,
        clock: FakeClock,
        scheduler: str | None,
        *,
        guarded: bool = True,
    ) -> None:
        self._store = store
        self._clock = clock
        self._scheduler = scheduler
        self._guarded = guarded

    def discover_scheduler(self) -> str | None:
        return self._scheduler

    def enroll(
        self,
        schedule: Schedule,
        checkpoint: Checkpoint,
        approval: Approval,
        *,
        opt_in: bool,
    ) -> bool:
        with self._store._lock:
            if (
                not opt_in
                or not self._scheduler
                or not self._guarded
                or schedule.scheduler != self.discover_scheduler()
                or not self._clock.now <= schedule.next_run < approval.expires
                or self._store.state(schedule.scope) is not None
            ):
                return False
            self._store.write(
                "enroll", Cycle(schedule, checkpoint, approval, checkpoint)
            )
            return True

    def next_run(self, scope: Scope) -> int | None:
        cycle = self._store.state(scope)
        if (
            cycle is not None
            and cycle.status in {"enrolled", "retry"}
            and cycle.schedule.scheduler == self.discover_scheduler()
            and self._clock.now < cycle.approval.expires
        ):
            return (
                cycle.retry_at
                if cycle.retry_at is not None
                else cycle.schedule.next_run
            )
        return None

    def state(self, scope: Scope) -> Cycle | None:
        return self._store.state(scope)

    def cancel(self, scope: Scope, person: str) -> bool:
        with self._store._lock:
            cycle = self._store.state(scope)
            if cycle is None or cycle.approval.person != person:
                return False
            if cycle.status != "cancelled":
                self._store.write("cancel", replace(cycle, status="cancelled"))
            return True

    def rollback(self, scope: Scope, person: str) -> bool:
        with self._store._lock:
            cycle = self._store.state(scope)
            if cycle is None or cycle.approval.person != person:
                return False
            if cycle.status == "rolled-back":
                return True
            if cycle.status != "completed":
                return False
            checkpoint = replace(
                cycle.initial,
                budget=cycle.checkpoint.budget,
                pending_outcomes=cycle.checkpoint.pending_outcomes,
            )
            self._store.write(
                "rollback", replace(cycle, status="rolled-back", checkpoint=checkpoint)
            )
            return True

    def queue_feedback(self, scope: Scope, event: str, feedback: str) -> bool:
        with self._store._lock:
            cycle = self._store.state(scope)
            if cycle is None or cycle.status == "cancelled":
                return False
            recorded = dict(cycle.feedback)
            if event in recorded:
                return recorded[event] == feedback
            self._store.write(
                "feedback",
                replace(cycle, feedback=(*cycle.feedback, (event, feedback))),
            )
            return True

    def receipts(self, scope: Scope) -> tuple[Receipt, ...]:
        with self._store._lock:
            return tuple(
                receipt
                for receipt in self._store._receipts.values()
                if receipt.scope == scope
            )

    def wake(self, scope: Scope, approval: Approval, action: Action) -> str:
        with self._store._lock:
            cycle = self._store.state(scope)
            if cycle is None:
                return "review-brief"
            if cycle.status in {"cancelled", "rolled-back"}:
                return cycle.status
            if (
                not self._guarded
                or self._scheduler != cycle.schedule.scheduler
                or approval != cycle.approval
                or action.person != approval.person
                or action.service != approval.service
                or action.tool not in approval.tools
                or action.environment != "fixture"
                or not action.redacted
                or not 0 <= action.cost <= approval.cost_limit
                or (cycle.action is not None and action != cycle.action)
            ):
                return "review-brief"
            # Past expiry only finish local bookkeeping for a saved proof.
            if self._clock.now >= approval.expires and cycle.status not in {
                "proved",
                "completed",
            }:
                return "expired"
            next_run = (
                cycle.retry_at
                if cycle.retry_at is not None
                else cycle.schedule.next_run
            )
            if self._clock.now < next_run:
                return "waiting"
            if cycle.status == "completed":
                return "duplicate"

            if cycle.status == "exhausted":
                return "exhausted"
            if cycle.status in {"enrolled", "retry"}:
                if not self._can_attempt(cycle, action):
                    return "exhausted"
                cycle = replace(
                    cycle,
                    status="intent",
                    attempts=cycle.attempts + 1,
                    action=action,
                    spent=cycle.spent + action.cost,
                    retry_at=None,
                    checkpoint=replace(
                        cycle.checkpoint, budget=cycle.checkpoint.budget - action.cost
                    ),
                )
                self._store.write("intent", cycle)
                outcomes = self._store._outcomes
                outcome = (
                    outcomes[cycle.attempts - 1]
                    if cycle.attempts <= len(outcomes)
                    else "unknown"
                )
                if outcome != "unknown":
                    self._store.write_receipt(Receipt(scope, cycle.attempts, outcome))

            if cycle.status == "intent":
                receipt = self._store._receipts.get((scope, cycle.attempts))
                if receipt is None:
                    return "reconcile"
                proof = (*cycle.proof, receipt)
                if receipt.outcome == "timed-out":
                    retry_at = self._clock.now + 1
                    can_retry = retry_at < approval.expires and self._can_attempt(
                        cycle, action
                    )
                    self._store.write(
                        "proof",
                        replace(
                            cycle,
                            status="retry" if can_retry else "exhausted",
                            retry_at=retry_at if can_retry else None,
                            proof=proof,
                        ),
                    )
                    return "retry-scheduled" if can_retry else "exhausted"

                cycle = replace(
                    cycle,
                    status="proved",
                    proof=proof,
                    checkpoint=replace(
                        cycle.checkpoint,
                        pending_outcomes=(
                            *cycle.checkpoint.pending_outcomes,
                            scope.work,
                        ),
                    ),
                )
                self._store.write("proof", cycle)

            checkpoint = replace(cycle.checkpoint, cursor="reviewed")
            self._store.write(
                "cursor", replace(cycle, status="completed", checkpoint=checkpoint)
            )
            return "completed"

    @staticmethod
    def _can_attempt(cycle: Cycle, action: Action) -> bool:
        return (
            cycle.attempts < cycle.approval.attempts
            and action.cost <= cycle.checkpoint.budget
            and cycle.spent + action.cost <= cycle.approval.cost_limit
        )
