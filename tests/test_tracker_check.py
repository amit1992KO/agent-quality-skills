"""Public tracker checks against disposable local Markdown files."""

from pathlib import Path

import pytest
from tracker_check import read_tracker

pytestmark = pytest.mark.unit

SPEC = """Status: ready-for-agent
Alignment: confirmed
Authority: Owner decision in the local trial brief
Revision: AQ-1
Scope: local only
- S1. Check the receipt.
"""
TICKET = """# 01 Receipt
Status: ready-for-agent
State: verified
Stage: align
Revision: AQ-1
Blocked by: none
Scope: local only

## Verification

Read back one local receipt.

## Acceptance criteria

- [x] S1. Check the receipt.
## Evidence
- S1 | results/proof.md | Read back one local receipt.

## Comments
Closure: The receipt matched the expected identifier.
"""


DROP_DECISION = "Dropped by: Trial owner\nReason: Duplicate of the review check.\n"


def tracker(root: Path, spec: str = SPEC, ticket: str = TICKET) -> Path:
    feature = root / ".scratch/quality-loop"
    issues = feature / "issues"
    issues.mkdir(parents=True)
    (feature / "spec.md").write_text(spec)
    (issues / "01-receipt.md").write_text(ticket)
    (root / "results").mkdir()
    (root / "results/proof.md").write_text("Receipt 123")
    return issues


def test_verified_ticket_links_criterion_to_local_proof(tmp_path: Path) -> None:
    tracker(tmp_path)
    (ticket,) = read_tracker(tmp_path)
    assert ticket["id"] == "01"
    assert ticket["title"] == "Receipt"
    assert ticket["stage"] == "align"
    assert ticket["state"] == "verified"
    assert ticket["revision"] == "AQ-1"
    assert ticket["blockers"] == []
    assert ticket["criteria"] == {"S1": "Check the receipt."}
    assert ticket["proof"] == {"S1": "results/proof.md"}


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("Revision: AQ-1", "Revision: AQ-2"),
        ("Revision: AQ-1", ""),
        ("# 01", "# 02"),
        ("ready-for-agent", "shipped"),
        ("Scope: local only", "Scope: production"),
        ("Scope: local only", ""),
        ("## Verification", "## No test"),
        ("## Evidence", "## Unrelated text"),
        ("## Acceptance criteria", "## Irrelevant"),
        ("ready-for-agent", "needs-info"),
        ("verified", "closed"),
        ("align", "deploy"),
        ("Stage: align", "Stage: trace\nStage: align"),
        ("- [x] S1. Check the receipt.", ""),
        ("- [x] S1.", "- [x] S1. Check the receipt.\n- [x] S1."),
        ("- [x] S1.", "- [x] S2."),
        ("Check the receipt.", "Approve without checking."),
    ],
)
def test_ticket_matches_the_spec_and_schema(tmp_path: Path, old: str, new: str) -> None:
    tracker(tmp_path, ticket=TICKET.replace(old, new))
    with pytest.raises(ValueError):
        read_tracker(tmp_path)


@pytest.mark.parametrize(
    "spec", [SPEC + "- S1. Duplicate.\n", SPEC + "- S2. Missing.\n", "", None]
)
def test_spec_is_required_complete_and_unambiguous(
    tmp_path: Path, spec: str | None
) -> None:
    issues = tracker(tmp_path, spec=spec or "")
    if spec is None:
        (issues.parent / "spec.md").unlink()
    with pytest.raises(ValueError):
        read_tracker(tmp_path)


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("- S1 |", "- S2 |"),
        ("- S1 |", "- S1 | results/proof.md | First result.\n- S1 |"),
        ("- S1 |", ""),
        ("[x]", "[ ]"),
        ("Read back one local receipt.", " "),
        ("results/proof.md", "results/missing.md"),
        ("results/proof.md", "results/../results/proof.md"),
        ("results/proof.md", "results"),
        ("## Comments", ""),
        ("The receipt matched the expected identifier.", ""),
    ],
)
def test_verification_needs_proof_and_comments(
    tmp_path: Path, old: str, new: str
) -> None:
    tracker(tmp_path, ticket=TICKET.replace(old, new))
    with pytest.raises(ValueError):
        read_tracker(tmp_path)


def test_proof_cannot_be_absolute_or_escape_by_symlink(tmp_path: Path) -> None:
    root = tmp_path / "local"
    issues = tracker(root)
    outside = tmp_path / "secret"
    outside.write_text("placeholder")
    (root / "link").symlink_to(outside)
    for path in ("link", str(root / "results/proof.md")):
        (issues / "01-receipt.md").write_text(TICKET.replace("results/proof.md", path))
        with pytest.raises(ValueError):
            read_tracker(root)


@pytest.mark.parametrize(
    ("first", "second", "blocker", "error"),
    [
        ("open", "open", "none", ""),
        ("verified", "verified", "none", ""),
        ("blocked", "open", "02", "cycle"),
        ("open", "open", "03", "unknown"),
        ("open", "verified", "none", "unverified"),
        ("dropped", "claimed", "none", "unverified"),
        ("claimed", "blocked", "02", "cycle"),
    ],
)
def test_prerequisites(
    tmp_path: Path, first: str, second: str, blocker: str, error: str
) -> None:
    first_ticket = TICKET.replace("verified", first).replace("none", blocker)
    if first == "dropped":
        first_ticket = first_ticket.partition("Closure:")[0] + DROP_DECISION
    issues = tracker(
        tmp_path,
        SPEC + "- S2. Check the receipt.\n",
        first_ticket,
    )
    other = TICKET.replace("01", "02").replace("S1", "S2").replace("none", "01")
    (issues / "02-review.md").write_text(other.replace("verified", second))
    if error:
        with pytest.raises(ValueError, match=error):
            read_tracker(tmp_path)
    else:
        assert read_tracker(tmp_path)[1]["blockers"] == ["01"]


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("Status", None),
        ("Status", "complete"),
        ("Alignment", None),
        ("Alignment", "pending"),
        ("Authority", None),
        ("Authority", "   "),
    ],
)
def test_parent_requires_authorization_fields(
    tmp_path: Path, field: str, value: str | None
) -> None:
    spec = "\n".join(
        line for line in SPEC.splitlines() if not line.startswith(field + ":")
    )
    if value is not None:
        spec = f"{field}: {value}\n{spec}"
    tracker(tmp_path, spec=spec)
    with pytest.raises(ValueError, match=rf"spec\.md.*{field}"):
        read_tracker(tmp_path)


@pytest.mark.parametrize("state", ["claimed", "verified"])
@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("ready-for-agent", "needs-info"),
        ("confirmed", "proposed"),
    ],
)
def test_active_work_needs_ready_and_confirmed_parent(
    tmp_path: Path, state: str, old: str, new: str
) -> None:
    tracker(tmp_path, SPEC.replace(old, new), TICKET.replace("verified", state))
    with pytest.raises(ValueError, match="parent spec"):
        read_tracker(tmp_path)


@pytest.mark.parametrize("example", ["## History\n", "~~~md\n", "```text\n"])
@pytest.mark.parametrize("active", [True, False])
def test_quoted_criteria_cannot_change_active_scope(
    tmp_path: Path, example: str, active: bool
) -> None:
    criterion = "- S1. Check the receipt.\n"
    header = SPEC.removesuffix(criterion)
    text = header + (criterion if active else "") + example + criterion
    if not example.startswith("#"):
        text += example[:3] + "\n"
    tracker(tmp_path, spec=text)
    if active:
        assert read_tracker(tmp_path)[0]["state"] == "verified"
    else:
        with pytest.raises(ValueError, match="lacks criteria"):
            read_tracker(tmp_path)


def test_historical_alignment_is_not_authority(tmp_path: Path) -> None:
    spec = SPEC.replace("Alignment: confirmed\n", "")
    tracker(tmp_path, spec=spec + "\n## History\n\n~~~\nAlignment: confirmed\n~~~\n")
    with pytest.raises(ValueError, match="Alignment"):
        read_tracker(tmp_path)


def test_proposed_work_can_stay_blocked(tmp_path: Path) -> None:
    spec = SPEC.replace("ready-for-agent", "needs-info").replace(
        "confirmed", "proposed"
    )
    ticket = TICKET.replace("ready-for-agent", "needs-info").replace(
        "verified", "blocked"
    )
    ticket = ticket.split("## Evidence")[0].replace("[x]", "[ ]") + "## Evidence\n"
    tracker(tmp_path, spec, ticket)
    assert read_tracker(tmp_path)[0]["state"] == "blocked"


@pytest.mark.parametrize(
    "row",
    [
        "- [ ] X1: Do a critical check",
        "  - X1. Do a critical check",
        "- X1: Do a critical check",
        "- X1. ",
        "* X1. Do a critical check",
        "- X1 Do a critical check",
        "- x1. Do a critical check",
        "- **X1.** Do a critical check",
        "- [X1. Do a critical check](example.md)",
        "- X 1. Do a critical check",
        "- X-1. Do a critical check",
        "X1. Do a critical check",
    ],
)
def test_spec_cannot_hide_malformed_criteria(tmp_path: Path, row: str) -> None:
    tracker(tmp_path, spec=SPEC + row + "\n")
    with pytest.raises(ValueError, match=r"spec\.md.*criterion"):
        read_tracker(tmp_path)


@pytest.mark.parametrize(
    ("section", "row"),
    [
        ("Acceptance criteria", "  - [ ] X1. Do a critical check"),
        ("Acceptance criteria", "- [ ] X1: Do a critical check"),
        ("Acceptance criteria", "- [X] X1. Do a critical check"),
        ("Acceptance criteria", "- [ ] Do a critical check"),
        ("Acceptance criteria", "- X1. Do a critical check"),
        ("Evidence", "- X1 | results/proof.md"),
        ("Evidence", "- X1|results/proof.md|missing spaces"),
        ("Evidence", "  - X1 | results/proof.md | hidden result"),
        ("Evidence", "- X1 | results/proof.md | result | unexpected field"),
    ],
)
def test_reject_malformed_rows_even_alongside_valid_rows(
    tmp_path: Path, section: str, row: str
) -> None:
    header = f"## {section}"
    tracker(tmp_path, ticket=TICKET.replace(header, f"{header}\n{row}"))
    with pytest.raises(ValueError, match=section):
        read_tracker(tmp_path)


@pytest.mark.parametrize(
    "comment",
    [
        "Claimed by the verifier.",
        "Claimed by the verifier.\nClosure:   ",
        "Claimed by the verifier.\n## Notes\nClosure: The receipt matched.",
        "Closure: Verified the receipt.\nClosure: Checked again.",
        "Claimed by the verifier.\n## Comments\nClosure: Verified the receipt.",
    ],
)
def test_claim_is_not_closure(tmp_path: Path, comment: str) -> None:
    ticket = TICKET.partition("Closure:")[0] + comment + "\n"
    tracker(tmp_path, ticket=ticket)
    with pytest.raises(ValueError, match="Closure|duplicate section"):
        read_tracker(tmp_path)


@pytest.mark.parametrize(
    ("comment", "missing"),
    [
        ("Claimed by the verifier.", "Dropped by"),
        ("Reason: Duplicate.", "Dropped by"),
        ("Dropped by: Trial owner", "Reason"),
        ("Dropped by:   \nReason: Duplicate.", "Dropped by"),
        ("Dropped by: Trial owner\nReason: ", "Reason"),
        ("Dropped by: Trial owner\n## Notes\nReason: Duplicate.", "Reason"),
        (DROP_DECISION, ""),
    ],
)
def test_dropping_work_records_who_decided_and_why(
    tmp_path: Path, comment: str, missing: str
) -> None:
    ticket = TICKET.partition("## Evidence")[0].replace("verified", "dropped")
    ticket = ticket.replace("[x]", "[ ]").replace("ready-for-agent", "wontfix")
    tracker(tmp_path, ticket=ticket + "## Evidence\n\n## Comments\n" + comment + "\n")
    if missing:
        with pytest.raises(ValueError, match=missing):
            read_tracker(tmp_path)
    else:
        assert read_tracker(tmp_path)[0]["state"] == "dropped"


@pytest.mark.parametrize(
    "row",
    [
        "1. The receipt shows the date.",
        "2) The receipt shows the date.",
        "1. S2. The receipt shows the date.",
        "### S2. The receipt shows the date.",
        "### S2 The receipt shows the date.",
        "#### Requirement 2: The receipt shows the date.",
        "| S2 | The receipt shows the date. |",
        "| **S2** | The receipt shows the date. |",
        "**S2.** The receipt shows the date.",
        "**S2** The receipt shows the date.",
        "S2 - The receipt shows the date.",
        "- **S2** The receipt shows the date.",
        "- S2 The receipt shows the date.",
        "- [S2](#s2) The receipt shows the date.",
        "- FR-2 The receipt shows the date.",
        "* US-1.2: The receipt shows the date.",
        "| FR-2 | The receipt shows the date. |",
        "- The receipt MUST show the date.",
        "The system SHALL show the date.",
    ],
)
def test_p4_requirements_in_another_format_are_reported(
    tmp_path: Path, row: str
) -> None:
    """A requirement the checker skips looks finished when nobody has done it."""
    tracker(tmp_path, f"{SPEC}\n## Requirements\n\n{row}\n")
    with pytest.raises(ValueError, match=r"spec\.md:10: .*- S1\. ") as error:
        read_tracker(tmp_path)
    assert row in str(error.value)


@pytest.mark.parametrize(
    ("text", "line"),
    [
        ("### Speed\n\n1. The receipt prints within a second.", 12),
        ("### Price\n\n| Item | Rule |\n| --- | --- |\n| Tax | Always shown |", 14),
        ("### Look\n\n#### Dates\n\n- The receipt shows the date.", 14),
        ("### The receipt shows the date", 10),
        ("### The receipt shows the date\n\nAlways.\n\n## Background", 10),
        ("### The receipt shows the date\n\n#### Why\n\n### Look", 10),
    ],
)
def test_p4_a_heading_inside_the_requirements_hides_nothing(
    tmp_path: Path, text: str, line: int
) -> None:
    tracker(tmp_path, f"{SPEC}\n## Requirements\n\n{text}\n")
    with pytest.raises(ValueError, match=rf"spec\.md:{line}: "):
        read_tracker(tmp_path)


@pytest.mark.parametrize(
    "text",
    [
        "## 2. The recheck bar",
        "### Why S1 matters",
        "| Choice | Reason |\n| --- | --- |\n| Keep S1 | It must hold |",
        "The receipt must show the date, as S1 says.",
        "- Receipts from 2024 are kept.",
        "- See S1 for the rule.",
        "| S1 | Ticket 01 |",
        "### S1 in detail",
        "MP3 files are out of scope.",
        "## Steps\n\n1. Open the box.\n2. Read the receipt.",
    ],
)
def test_ordinary_text_is_not_a_requirement(tmp_path: Path, text: str) -> None:
    tracker(tmp_path, f"{SPEC}\n## Background\n\n{text}\n")
    (ticket,) = read_tracker(tmp_path)
    assert set(ticket["criteria"]) == {"S1"}


def test_p4_extra_spaces_in_a_heading_hide_nothing(tmp_path: Path) -> None:
    text = "##   Requirements\n\n### Speed\n\n1. The receipt prints at once.\n"
    tracker(tmp_path, f"{SPEC}\n{text}")
    with pytest.raises(ValueError, match=r"spec\.md:12: "):
        read_tracker(tmp_path)


@pytest.mark.parametrize("between", ["", "#### Layout\n\n"])
def test_a_long_heading_above_a_criterion_is_only_a_heading(
    tmp_path: Path, between: str
) -> None:
    title = f"## Requirements\n\n### What the receipt has to show\n\n{between}- S1."
    assert SPEC.count("- S1.") == 1
    tracker(tmp_path, SPEC.replace("- S1.", title))
    (ticket,) = read_tracker(tmp_path)
    assert set(ticket["criteria"]) == {"S1"}
