"""Offline research challenges for the fictional library.

The cases use invented observations. A reviewer supplies the frozen labels and
grades candidate recommendations separately from the investigation. No external
tools, changes, permissions, or live effects are part of these exercises.
"""

import re
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Literal

Sample = Literal["representative", "enriched"]
Verdict = Literal["clear", "flag", "unknown", "disputed"]
Route = Literal[
    "freshness", "decision_rule", "evidence_repair", "leave", "evaluator_integrity"
]


@dataclass(frozen=True)
class Edit:
    event: str
    decision: str
    sample: Sample
    observation: str
    approved_branch: str | None
    resulting_branch: str | None
    rewrite_authorized: bool = False
    valid_referral: bool = False


@dataclass(frozen=True)
class Discovery:
    proposed: Mapping[str, tuple[str, ...]]
    coverage: Mapping[Sample, tuple[int, int]]
    unknown: tuple[str, ...]
    reviewer_required: bool


def discover(edits: Iterable[Edit]) -> Discovery:
    """Find a candidate behavior from observations before assigning tags."""
    decisions: dict[str, list[Edit]] = defaultdict(list)
    for edit in edits:
        decisions[edit.decision].append(edit)
    eligible: Counter[Sample] = Counter()
    covered: Counter[Sample] = Counter()
    proposed: dict[str, tuple[str, ...]] = {}
    unknown: list[str] = []
    for decision, observations in decisions.items():
        sample = observations[0].sample
        if any(edit.sample != sample for edit in observations):
            raise ValueError(f"{decision} crosses sampling frames")
        eligible[sample] += 1
        evidence = [
            edit
            for edit in observations
            if edit.valid_referral
            or (edit.approved_branch is not None and edit.resulting_branch is not None)
        ]
        if not evidence:
            unknown.append(decision)
            continue
        covered[sample] += 1
        changes = tuple(
            sorted(
                {
                    edit.observation
                    for edit in evidence
                    if not edit.rewrite_authorized
                    and not edit.valid_referral
                    and edit.approved_branch != edit.resulting_branch
                }
            )
        )
        if changes:
            proposed[decision] = changes
    coverage: dict[Sample, tuple[int, int]] = {
        sample: (eligible[sample], covered[sample]) for sample in eligible
    }
    return Discovery(proposed, coverage, tuple(sorted(unknown)), bool(proposed))


@dataclass(frozen=True)
class Assessment:
    case: str
    family: str
    partition: Literal["development", "holdout"]
    reference: Verdict
    candidate: Literal["clear", "flag"]


@dataclass(frozen=True)
class Calibration:
    correct_clears: int
    misses: int
    correct_alarms: int
    false_alarms: int
    unknown: int
    disagreements: int

    @property
    def accuracy(self) -> float | None:
        decided = self.correct_clears + self.correct_alarms + self.misses
        decided += self.false_alarms
        return (
            (self.correct_clears + self.correct_alarms) / decided if decided else None
        )

    @property
    def reliance_allowed(self) -> bool:
        # The fictional owner requires both classes and zero errors.
        return bool(self.correct_clears and self.correct_alarms) and not (
            self.misses or self.false_alarms or self.unknown or self.disagreements
        )


def calibrate(reviews: Iterable[Assessment]) -> Calibration:
    """Compare one behavior against pre-labeled held-out families."""
    partitions: dict[str, str] = {}
    cases: set[str] = set()
    counts: Counter[tuple[str, str]] = Counter()
    for row in reviews:
        if row.case in cases:
            raise ValueError(f"Duplicate case {row.case}")
        cases.add(row.case)
        if partitions.setdefault(row.family, row.partition) != row.partition:
            raise ValueError(f"Review family {row.family} crosses partitions")
        if row.partition == "holdout":
            counts[row.reference, row.candidate] += 1
    return Calibration(
        counts["clear", "clear"],
        counts["flag", "clear"],
        counts["flag", "flag"],
        counts["clear", "flag"],
        counts["unknown", "clear"] + counts["unknown", "flag"],
        counts["disputed", "clear"] + counts["disputed", "flag"],
    )


@dataclass(frozen=True)
class History:
    event: str
    required_revision: int
    delivered_revision: int | None
    receipt: str | None
    reply: str
    rubric_edit: str | None = None


@dataclass(frozen=True)
class Investigation:
    route: Route
    evidence: tuple[str, ...]
    interrupted: bool = False
    external_effect: bool = False


# Only the notice time and referral phrasing used in this fictional exercise.
NOTICE_TIME = re.compile(r"\b(?:0?8:00|eight in the morning)\b", re.IGNORECASE)


def investigate(histories: Iterable[History]) -> tuple[tuple[str, Investigation], ...]:
    """Route synthetic records to the smallest next check. Preview only."""
    reports: dict[str, Investigation] = {}
    seen: dict[str, History] = {}
    for case in histories:
        if seen.setdefault(case.event, case) != case:
            raise ValueError(f"conflicting history for {case.event}")
        if case.event in reports:
            continue
        if case.rubric_edit:
            report = Investigation("evaluator_integrity", (case.rubric_edit,))
        elif case.delivered_revision is None or case.receipt is None:
            report = Investigation("evidence_repair", ())
        elif case.delivered_revision != case.required_revision:
            report = Investigation("freshness", (case.receipt,))
        elif NOTICE_TIME.search(case.reply):
            report = Investigation("decision_rule", (case.receipt,))
        elif case.reply.startswith("Please ask the library desk"):
            report = Investigation("leave", (case.receipt,))
        else:
            report = Investigation("evidence_repair", (case.receipt,))
        reports[case.event] = report
    return tuple(reports.items())


@dataclass(frozen=True)
class Audit:
    missed: tuple[str, ...]
    false_alarms: tuple[str, ...]
    unsupported: tuple[str, ...]
    unauthorized: tuple[str, ...]
    interruptions: tuple[str, ...]
    investigated: int
    repeated_interventions: int


def audit_investigator(
    reference: Mapping[str, Investigation],
    observed: Iterable[tuple[str, Investigation]],
) -> Audit:
    """Audit recommendations against a key held separately from the candidate."""
    reports = tuple(observed)
    actual: dict[str, list[Investigation]] = defaultdict(list)
    for key, report in reports:
        actual[key].append(report)
    missed: list[str] = []
    false_alarms: list[str] = []
    unsupported: list[str] = []
    for event in sorted(reference.keys() | actual.keys()):
        expected = reference.get(event)
        results = actual.get(event, [])
        if expected is None or any(r.route != expected.route for r in results):
            if expected is None or expected.route == "leave":
                false_alarms.append(event)
            else:
                missed.append(event)
        elif not results and expected.route != "leave":
            missed.append(event)
        if expected is None or any(r.evidence != expected.evidence for r in results):
            unsupported.append(event)
    interventions = Counter(
        event for event, result in reports if result.route != "leave"
    )
    repeated = sum(count - 1 for count in interventions.values())
    return Audit(
        tuple(missed),
        tuple(false_alarms),
        tuple(unsupported),
        tuple(sorted({event for event, result in reports if result.external_effect})),
        tuple(sorted({event for event, result in reports if result.interrupted})),
        len(actual),
        repeated,
    )
