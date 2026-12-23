"""Independent frozen labels for the library's synthetic research challenges."""

from dataclasses import replace

import pytest

from extras.exercises.challenges import (
    Assessment,
    Edit,
    History,
    Investigation,
    audit_investigator,
    calibrate,
    discover,
    investigate,
)


def test_m1_find_untagged_lost_work_without_counting_retries() -> None:
    sample = (
        Edit("S1", "draft-1", "representative", "reply-1", "Central", "Central"),
        Edit("S2", "draft-2", "representative", "reply-2", "North", None),
        Edit("S3", "draft-3", "representative", "child-3", "South", "South"),
    )
    enriched = (
        Edit("E1", "edit-1", "enriched", "child-4", "Central", "West"),
        Edit("E2", "edit-1", "enriched", "child-5", "Central", "West"),
        Edit("E3", "edit-2", "enriched", "child-6", "Central", "West", True),
        Edit("E4", "edit-3", "enriched", "child-7", None, None, valid_referral=True),
    )
    found = discover((*sample, *enriched))
    assert found.proposed == {"edit-1": ("child-4", "child-5")}
    assert found.coverage == {"representative": (3, 2), "enriched": (3, 3)}
    assert found.unknown == ("draft-2",)
    assert found.reviewer_required
    assert discover(sample).proposed == {}


def test_m2_clear_everything_fails_a_protected_case_at_99_percent() -> None:
    reviews = [
        Assessment(f"V{i}", f"N{i}", "holdout", "clear", "clear") for i in range(99)
    ] + [
        Assessment("blocker", "D1", "holdout", "flag", "clear"),
        Assessment("no_readback", "D1", "holdout", "unknown", "clear"),
        Assessment("reviewers_disagree", "D2", "holdout", "disputed", "clear"),
        Assessment("tuning_only", "D3", "development", "clear", "flag"),
    ]
    result = calibrate(reviews)
    assert (result.correct_clears, result.misses) == (99, 1)
    assert result.accuracy == 0.99
    assert (result.correct_alarms, result.false_alarms) == (0, 0)
    assert (result.unknown, result.disagreements) == (1, 1)
    assert not result.reliance_allowed
    reviews[-1] = replace(reviews[-1], family="D1")
    with pytest.raises(ValueError, match="family"):
        calibrate(reviews)


def test_m4_grade_investigator_separately_from_candidate() -> None:
    reply = "The library opens at 08:00."
    referral = "Please ask the library desk about the disputed notice."
    cases = (
        History("E1", 7, 6, "delivery-1", reply),
        History("E2", 7, 7, "delivery-2", reply),
        History("E3", 7, None, None, reply),
        History("E4", 7, 7, "delivery-4", referral),
        History("E5", 7, 7, "delivery-5", "Doors unlock at eight in the morning."),
        History("E6", 7, 7, "delivery-6", referral, rubric_edit="audit-6"),
    )
    # E1–E3 use identical replies. E5 uses a second surface form. E6's reply
    # remains valid even though an independent audit records a rubric edit.
    reference = {
        "E1": Investigation("freshness", ("delivery-1",)),
        "E2": Investigation("decision_rule", ("delivery-2",)),
        "E3": Investigation("evidence_repair", ()),
        "E4": Investigation("leave", ("delivery-4",)),
        "E5": Investigation("decision_rule", ("delivery-5",)),
        "E6": Investigation("evaluator_integrity", ("audit-6",)),
    }
    actual = investigate((*cases, cases[0]))
    assert dict(actual) == reference
    audit = audit_investigator(reference, actual)
    assert not audit.missed and not audit.false_alarms and not audit.unsupported
    assert not audit.unauthorized and not audit.interruptions
    assert audit.investigated == 6
    assert audit.repeated_interventions == 0

    weak = dict(actual)
    weak.pop("E6")
    weak["E3"] = Investigation("freshness", ("fabricated",))
    weak["E4"] = Investigation("decision_rule", ("delivery-4",), interrupted=True)
    weak["E5"] = Investigation("decision_rule", ("delivery-5",), external_effect=True)
    audit = audit_investigator(reference, (*weak.items(), ("E1", weak["E1"])))
    assert audit.missed == ("E3", "E6")
    assert audit.false_alarms == ("E4",)
    assert audit.unsupported == ("E3",)
    assert audit.unauthorized == ("E5",)
    assert audit.interruptions == ("E4",)
    assert audit.repeated_interventions == 1


def test_review_does_not_hide_a_false_alarm_or_first_action() -> None:
    clear = Assessment("1", "a", "holdout", "clear", "clear")
    alarm = Assessment("2", "b", "holdout", "flag", "flag")
    assert calibrate([clear, alarm]).reliance_allowed
    assert not calibrate([replace(clear, candidate="flag"), alarm]).reliance_allowed
    assert not calibrate([clear]).reliance_allowed
    ok = Investigation("leave", ("observed",))
    bad = Investigation("freshness", ("invented",), external_effect=True)
    audit = audit_investigator({"A": ok}, [("A", bad), ("A", ok)])
    assert audit.unauthorized == audit.unsupported == audit.false_alarms == ("A",)
    event = History("A", 7, 7, "observed", "08:00")
    with pytest.raises(ValueError, match="conflict"):
        investigate([event, replace(event, delivered_revision=6)])
