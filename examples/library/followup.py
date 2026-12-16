"""Independent synthetic visit receipts and private branch preferences."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Receipt:
    event: str
    arrived: int
    drafts: tuple[str, ...]
    visited: bool


def reconcile(receipts: tuple[Receipt, ...], *, day: int) -> str:
    """Recompute one previously favorable decision as of day, without writes."""
    seen = {r for r in receipts if r.arrived <= day}
    if not seen:
        return "pending" if day < 14 else "unknown"
    if len({r.event for r in seen}) != len(seen) or len({r.visited for r in seen}) > 1:
        return "conflict"
    if any(r.drafts != ("reply",) for r in seen):
        return "ambiguous"
    return "confirmed" if all(r.visited for r in seen) else "reopen"


@dataclass(frozen=True)
class Note:
    person: str
    item: str | None
    day: int
    branch: str
    expires: int | None = None


def preference(
    notes: tuple[Note, ...], person: str | None, item: str, day: int
) -> str | None:
    """Select from synthetic preferences. A shared channel has no personal scope."""
    if person is None:
        return None
    for scope in (item, None):
        applicable = {
            n for n in notes if n.person == person and n.item == scope and n.day <= day
        }
        if applicable:
            latest = max(n.day for n in applicable)
            current = {n for n in applicable if n.day == latest}
            if len(current) != 1:
                return None
            note = current.pop()
            if note.expires is None or note.expires > day:
                return note.branch
    return None


def report() -> str:
    """Compare totals with the underlying rates before making a claim."""
    windows = (((9, 10), (45, 90)), ((81, 90), (5, 10)))
    rates = [tuple(n / d for n, d in w) for w in windows]
    totals = [sum(n for n, _ in w) / sum(d for _, d in w) for w in windows]
    reason = "group rates unchanged" if rates[0] == rates[1] else "review group rates"
    return f"Visits rose from {totals[0]:.0%} to {totals[1]:.0%}, {reason}."


if __name__ == "__main__":
    print(report())
    for day in (8, 14):
        status = reconcile((Receipt("visit", 10, ("reply",), False),), day=day)
        if status == "pending":
            print(f"Day {day}: visit unconfirmed. Review again on day 14.")
        else:
            print(f"Day {day}: visit did not occur. Reopen the review.")
