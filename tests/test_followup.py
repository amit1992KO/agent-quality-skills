"""Challenge a delayed benefit claim and a proposed memory change."""

from examples.library.followup import Note, Receipt, preference, reconcile, report


def test_reopen_the_original_visit_only_once() -> None:
    late = Receipt("v1", 10, ("reply",), False)
    assert reconcile((), day=8) == "pending"
    assert reconcile((late,), day=8) == "pending"
    assert reconcile((), day=14) == "unknown"
    assert reconcile((late, late), day=14) == "reopen"
    assert reconcile((late, Receipt("v2", 11, ("reply",), True)), day=14) == "conflict"
    assert reconcile((Receipt("v3", 12, ("a", "b"), True),), day=14) == "ambiguous"
    assert "54% to 86%" in report()
    assert "unchanged" in report()


def test_personal_updates_are_scoped_and_reversible() -> None:
    old = Note("A", None, 1, "central")
    local = Note("A", "today", 2, "north", expires=4)
    updated = Note("A", None, 3, "east")
    snapshot = (old, local, local)
    assert preference(snapshot, "A", "today", 2) == "north"
    assert preference(snapshot, "A", "other", 2) == "central"
    assert preference(snapshot, "B", "today", 2) is None
    assert preference(snapshot, None, "today", 2) is None
    assert preference(snapshot + (updated,), "A", "today", 4) == "east"
    assert preference(snapshot, "A", "today", 4) == "central"
    conflict = Note("A", None, 3, "south")
    assert preference((updated, conflict), "A", "today", 4) is None
