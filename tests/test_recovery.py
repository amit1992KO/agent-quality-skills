"""Exercise the fictional library cycle through its fake host."""

import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from examples.library import recovery as fixture  # noqa: E402

pytestmark = pytest.mark.unit


SCOPE = fixture.Scope("library", "review-hours", "notice-12")
CHECKPOINT = fixture.Checkpoint("compare", "workflow-4", "knowledge-3", "judge-2", 6)
APPROVAL = fixture.Approval(
    "approval-7", "librarian", "quality-service", ("write-review",), 4, 30, 2
)
ACTION = fixture.Action("librarian", "quality-service", "write-review", 2)
PREVIEW = fixture.Schedule(SCOPE, "library-scheduler", 10)


def test_fake_scheduler_requires_enrollment_and_verifies_cancellation() -> None:
    store = fixture.FakeStore()
    clock = fixture.FakeClock(0)
    assert fixture.FakeHost(store, clock, None).discover_scheduler() is None
    host = fixture.FakeHost(store, clock, "library-scheduler")
    assert host.discover_scheduler() == "library-scheduler"
    assert host.next_run(SCOPE) is None
    assert host.wake(SCOPE, APPROVAL, ACTION) == "review-brief"

    assert not host.enroll(PREVIEW, CHECKPOINT, APPROVAL, opt_in=False)
    assert host.next_run(SCOPE) is None
    assert host.enroll(PREVIEW, CHECKPOINT, APPROVAL, opt_in=True)
    assert host.next_run(SCOPE) == 10
    assert host.wake(SCOPE, APPROVAL, ACTION) == "waiting"

    assert host.cancel(SCOPE, "librarian")
    assert host.next_run(SCOPE) is None
    clock.now = 10
    resumed = fixture.FakeHost(store, clock, "library-scheduler")
    assert resumed.wake(SCOPE, APPROVAL, ACTION) == "cancelled"
    state = resumed.state(SCOPE)
    assert state is not None
    assert state.checkpoint == CHECKPOINT


def enrolled_host(
    store: fixture.FakeStore, clock: fixture.FakeClock
) -> fixture.FakeHost:
    host = fixture.FakeHost(store, clock, "library-scheduler")
    assert host.enroll(PREVIEW, CHECKPOINT, APPROVAL, opt_in=True)
    clock.now = 10
    return host


def test_saved_proof_is_recovered_before_cursor_advances() -> None:
    def interrupt(write: str, edge: str) -> None:
        if (write, edge) == ("proof", "after"):
            raise InterruptedError

    store = fixture.FakeStore(interrupt)
    clock = fixture.FakeClock(0)
    host = enrolled_host(store, clock)
    with pytest.raises(InterruptedError):
        host.wake(SCOPE, APPROVAL, ACTION)
    state = host.state(SCOPE)
    assert state is not None
    assert state.checkpoint == fixture.Checkpoint(
        "compare", "workflow-4", "knowledge-3", "judge-2", 4, ("notice-12",)
    )
    assert len(state.proof) == 1
    assert state.proof[0].outcome == "confirmed"
    assert state.checkpoint.cursor == "compare"

    clock.now = APPROVAL.expires  # Local receipt bookkeeping remains safe.
    resumed = fixture.FakeHost(store, clock, "library-scheduler")
    assert resumed.wake(SCOPE, APPROVAL, ACTION) == "completed"
    recovered = resumed.state(SCOPE)
    assert recovered is not None
    assert recovered.checkpoint.cursor == "reviewed"
    assert recovered.proof == state.proof
    assert resumed.wake(SCOPE, APPROVAL, ACTION) == "duplicate"
    assert resumed.receipts(SCOPE) == state.proof


@pytest.mark.parametrize(
    ("scheduler", "approval", "action", "guarded", "now", "result"),
    [
        ("second-scheduler", APPROVAL, ACTION, True, 10, "review-brief"),
        (
            "library-scheduler",
            replace(APPROVAL, revision="approval-8"),
            ACTION,
            True,
            10,
            "review-brief",
        ),
        (
            "library-scheduler",
            APPROVAL,
            replace(ACTION, person="visitor"),
            True,
            10,
            "review-brief",
        ),
        (
            "library-scheduler",
            APPROVAL,
            replace(ACTION, service="other-service"),
            True,
            10,
            "review-brief",
        ),
        (
            "library-scheduler",
            APPROVAL,
            replace(ACTION, tool="send-email"),
            True,
            10,
            "review-brief",
        ),
        (
            "library-scheduler",
            APPROVAL,
            replace(ACTION, cost=5),
            True,
            10,
            "review-brief",
        ),
        (
            "library-scheduler",
            APPROVAL,
            replace(ACTION, cost=-1),
            True,
            10,
            "review-brief",
        ),
        (
            "library-scheduler",
            APPROVAL,
            replace(ACTION, environment="live"),
            True,
            10,
            "review-brief",
        ),
        (
            "library-scheduler",
            APPROVAL,
            replace(ACTION, redacted=False),
            True,
            10,
            "review-brief",
        ),
        ("library-scheduler", APPROVAL, ACTION, False, 10, "review-brief"),
        ("library-scheduler", APPROVAL, ACTION, True, 30, "expired"),
    ],
)
def test_authority_is_checked_at_the_host_before_progress(
    scheduler: str,
    approval: fixture.Approval,
    action: fixture.Action,
    guarded: bool,
    now: int,
    result: str,
) -> None:
    store = fixture.FakeStore()
    clock = fixture.FakeClock(0)
    host = enrolled_host(store, clock)
    initial = host.state(SCOPE)
    clock.now = now
    resumed = fixture.FakeHost(store, clock, scheduler, guarded=guarded)
    assert resumed.wake(SCOPE, approval, action) == result
    assert host.state(SCOPE) == initial
    assert resumed.receipts(SCOPE) == ()


def test_cancel_interrupts_an_unfinished_intent_and_preserves_ordinary_feedback() -> (
    None
):
    def interrupt(write: str, edge: str) -> None:
        if (write, edge) == ("external", "before"):
            raise InterruptedError

    store = fixture.FakeStore(interrupt)
    clock = fixture.FakeClock(0)
    host = enrolled_host(store, clock)
    assert host.queue_feedback(
        SCOPE, "event-1", "visitor reported a different posted time"
    )
    with pytest.raises(InterruptedError):
        host.wake(SCOPE, APPROVAL, ACTION)
    assert not host.cancel(SCOPE, "visitor")
    assert host.cancel(SCOPE, "librarian")

    resumed = fixture.FakeHost(store, clock, "library-scheduler")
    assert resumed.wake(SCOPE, APPROVAL, ACTION) == "cancelled"
    assert resumed.receipts(SCOPE) == ()
    state = resumed.state(SCOPE)
    assert state is not None
    assert state.feedback == (("event-1", "visitor reported a different posted time"),)
    assert state.checkpoint.cursor == "compare"


@pytest.mark.parametrize(
    ("outcomes", "last_result", "last_outcome"),
    [
        (("timed-out", "confirmed"), "completed", "confirmed"),
        (("timed-out", "timed-out"), "exhausted", "timed-out"),
    ],
)
def test_only_a_proved_timeout_schedules_a_bounded_retry(
    outcomes: tuple[fixture.Outcome, ...],
    last_result: str,
    last_outcome: fixture.Outcome,
) -> None:
    store = fixture.FakeStore(outcomes=outcomes)
    clock = fixture.FakeClock(0)
    host = enrolled_host(store, clock)
    assert host.wake(SCOPE, APPROVAL, ACTION) == "retry-scheduled"
    assert host.next_run(SCOPE) == 11
    assert host.wake(SCOPE, APPROVAL, ACTION) == "waiting"
    clock.now = 11
    assert host.wake(SCOPE, APPROVAL, ACTION) == last_result
    assert [(r.attempt, r.outcome) for r in host.receipts(SCOPE)] == [
        (1, "timed-out"),
        (2, last_outcome),
    ]
    assert host.next_run(SCOPE) is None
    clock.now = 12
    assert host.wake(SCOPE, APPROVAL, ACTION) in {"duplicate", "exhausted"}
    assert len(host.receipts(SCOPE)) == 2


def test_rollback_restores_the_previous_checkpoint_and_keeps_evidence() -> None:
    store = fixture.FakeStore()
    host = enrolled_host(store, fixture.FakeClock(0))
    assert host.wake(SCOPE, APPROVAL, ACTION) == "completed"
    assert not host.rollback(SCOPE, "visitor")
    assert host.rollback(SCOPE, "librarian")
    state = host.state(SCOPE)
    assert state is not None
    assert state.checkpoint == replace(
        CHECKPOINT, budget=4, pending_outcomes=("notice-12",)
    )
    assert state.proof == host.receipts(SCOPE)
    assert host.wake(SCOPE, APPROVAL, ACTION) == "rolled-back"


@pytest.mark.parametrize("stage", ["enroll", "intent", "external", "proof", "cursor"])
@pytest.mark.parametrize("edge", ["before", "after"])
def test_crashing_at_each_cycle_write_compares_with_uninterrupted_replay(
    stage: str, edge: str
) -> None:
    uninterrupted = enrolled_host(fixture.FakeStore(), fixture.FakeClock(0))
    assert uninterrupted.wake(SCOPE, APPROVAL, ACTION) == "completed"
    assert uninterrupted.receipts(SCOPE) == (fixture.Receipt(SCOPE, 1, "confirmed"),)

    tripped = False

    def interrupt(write: str, when: str) -> None:
        nonlocal tripped
        if (write, when) == (stage, edge) and not tripped:
            tripped = True
            raise InterruptedError

    store = fixture.FakeStore(interrupt)
    clock = fixture.FakeClock(0)
    with pytest.raises(InterruptedError):
        host = enrolled_host(store, clock)
        host.wake(SCOPE, APPROVAL, ACTION)
    assert tripped

    resumed = fixture.FakeHost(store, clock, "library-scheduler")
    if resumed.state(SCOPE) is None:
        assert resumed.enroll(PREVIEW, CHECKPOINT, APPROVAL, opt_in=True)
    clock.now = 10
    result = resumed.wake(SCOPE, APPROVAL, ACTION)

    if (stage, edge) in {("intent", "after"), ("external", "before")}:
        assert result == "reconcile"
        clock.now = 20
        assert resumed.wake(SCOPE, APPROVAL, ACTION) == "reconcile"
        state = resumed.state(SCOPE)
        assert state is not None
        assert state.checkpoint.cursor == "compare"
        assert state.attempts == 1
        assert state.proof == resumed.receipts(SCOPE) == ()
    else:
        assert result in {"completed", "duplicate"}
        assert resumed.state(SCOPE) == uninterrupted.state(SCOPE)
        assert resumed.receipts(SCOPE) == uninterrupted.receipts(SCOPE)


def test_concurrent_wakes_share_one_receipt_and_distinct_scopes_do_not() -> None:
    store = fixture.FakeStore()
    clock = fixture.FakeClock(0)
    host = enrolled_host(store, clock)
    scopes = (
        SCOPE,
        replace(SCOPE, project="archives"),
        replace(SCOPE, purpose="verify-eval"),
        replace(SCOPE, work="notice-13"),
    )
    for scope in scopes[1:]:
        assert host.enroll(
            replace(PREVIEW, scope=scope), CHECKPOINT, APPROVAL, opt_in=True
        )

    def wake(scope: fixture.Scope) -> str:
        return fixture.FakeHost(store, clock, "library-scheduler").wake(
            scope, APPROVAL, ACTION
        )

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(wake, scopes * 2))

    assert sorted(results) == ["completed"] * 4 + ["duplicate"] * 4
    for scope in scopes:
        assert host.receipts(scope) == (fixture.Receipt(scope, 1, "confirmed"),)


@pytest.mark.parametrize("stage", ["feedback", "cancel", "rollback"])
@pytest.mark.parametrize("edge", ["before", "after"])
def test_interrupting_control_writes_leaves_retryable_state(
    stage: str, edge: str
) -> None:
    tripped = False

    def interrupt(write: str, when: str) -> None:
        nonlocal tripped
        if (write, when) == (stage, edge) and not tripped:
            tripped = True
            raise InterruptedError

    store = fixture.FakeStore(interrupt)
    clock = fixture.FakeClock(0)
    host = enrolled_host(store, clock)

    def apply_control(target: fixture.FakeHost) -> bool:
        if stage == "feedback":
            return target.queue_feedback(SCOPE, "event-2", "New posted hours")
        if stage == "cancel":
            return target.cancel(SCOPE, "librarian")
        return target.rollback(SCOPE, "librarian")

    if stage == "rollback":
        assert host.wake(SCOPE, APPROVAL, ACTION) == "completed"
    with pytest.raises(InterruptedError):
        apply_control(host)
    assert tripped

    resumed = fixture.FakeHost(store, clock, "library-scheduler")
    assert apply_control(resumed)
    state = resumed.state(SCOPE)
    assert state is not None
    if stage == "feedback":
        assert state.feedback == (("event-2", "New posted hours"),)
        assert resumed.wake(SCOPE, APPROVAL, ACTION) == "completed"
    elif stage == "cancel":
        assert resumed.wake(SCOPE, APPROVAL, ACTION) == "cancelled"
        assert resumed.receipts(SCOPE) == ()
    else:
        assert state.checkpoint.cursor == "compare"
        assert resumed.wake(SCOPE, APPROVAL, ACTION) == "rolled-back"
        assert state.proof == (fixture.Receipt(SCOPE, 1, "confirmed"),)
