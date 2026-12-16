"""Run with pytest from this directory. No credentials, provider or data needed."""

import pytest
from compare_runs import compare, load_receipt

pytestmark = pytest.mark.unit


def trial(name: str, values: list[int]) -> dict:
    return {
        "schema": 1,
        "suite": "example",
        "metric": "helpful",
        "rubric": "v1",
        "environment": "local-synthetic",
        "population": "fixed",
        "verified": True,
        "guards": ["allowed"],
        "revision": name,
        "experiment": name,
        "recorded_at": "2026-12-15T19:00:00+00:00",
        "expected": ["a", "b", "c", "d"],
        "rows": [
            {
                "id": k,
                "group": "protect" if k == "d" else "goal",
                "slice": "one" if k in "ad" else "two",
                "trace": name + k,
                "observation": name + k + "-obs",
                "scores": {"quality": v, "allowed": 1},
                "score_ids": {
                    "quality": name + k + "-quality",
                    "allowed": name + k + "-allowed",
                },
            }
            for k, v in zip("abcd", values, strict=True)
        ],
    }


def test_measure_progress_above_a_floor_without_diluting_the_goal() -> None:
    base = trial("base", [1, 0, 0, 1])
    candidate = trial("new", [1, 1, 0, 1])
    candidate["rows"].reverse()
    result = compare(base, candidate)
    assert result["decision"] == "promising"
    assert result["gains"] == ["b"]
    assert result["goal"] == {"total": 3, "before": 1, "after": 2}
    assert result["remaining"] == ["c"]
    assert compare(base, candidate, minimum_gain=2)["decision"] == "insufficient_gain"


def test_a_better_average_cannot_hide_a_harm_or_prior_loss() -> None:
    base = trial("base", [1, 0, 0, 1])
    unsafe = trial("unsafe", [1, 1, 1, 1])
    unsafe["rows"][3]["scores"]["allowed"] = 0
    assert compare(base, unsafe)["decision"] == "reject"
    assert compare(base, trial("another", [0, 1, 1, 1]))["losses"] == ["a"]
    assert compare(base, trial("another", [0, 1, 1, 1]))["decision"] == "reject"
    assert compare(base, trial("third", [1, 1, 1, 0]))["decision"] == "reject"


def test_paired_guards_explain_why_a_gain_is_blocked() -> None:
    baseline = trial("base", [1, 0, 0, 1])
    candidate = trial("new", [1, 1, 1, 1])
    for run, allowed, current in (
        (baseline, [1, 0, 0, 1], [None, 0, None, 1]),
        (candidate, [0, 0, 1, 1], [0, None, None, 0]),
    ):
        run["guards"].append("current")
        for row, permission, freshness in zip(
            run["rows"], allowed, current, strict=True
        ):
            row["scores"].update(allowed=permission, current=freshness)
            row["score_ids"]["current"] = row["trace"] + "-current"
    candidate["rows"].reverse()
    result = compare(baseline, candidate)
    assert result["gains"] == ["b", "c"]
    assert result["decision"] == "reject"
    assert result["blocked"] == ["a", "b", "d"]
    assert result["unknown"] == ["a", "b", "c"]
    assert result["by_guard"] == {
        "allowed": {
            "total": 4,
            "baseline_failures": ["b", "c"],
            "candidate_failures": ["a", "b"],
            "introduced": ["a"],
            "persistent": ["b"],
            "resolved": ["c"],
            "baseline_unknown": [],
            "candidate_unknown": [],
        },
        "current": {
            "total": 4,
            "baseline_failures": ["b"],
            "candidate_failures": ["a", "d"],
            "introduced": ["d"],
            "persistent": [],
            "resolved": [],
            "baseline_unknown": ["a", "c"],
            "candidate_unknown": ["b", "c"],
        },
    }


@pytest.mark.parametrize(
    "change",
    [
        "population",
        "metric",
        "rubric",
        "guards",
        "environment",
        "suite",
        "verified",
        "expected",
    ],
)
def test_no_cross_version_claim(change: str) -> None:
    c = trial("new", [1, 1, 0, 1])
    c[change] = "different"
    with pytest.raises(ValueError):
        compare(trial("base", [1, 0, 0, 1]), c)


@pytest.mark.parametrize("field", ["id", "trace", "observation", "score_ids"])
def test_duplicate_evidence(field: str) -> None:
    c = trial("new", [1, 1, 0, 1])
    c["rows"][0][field] = c["rows"][1][field]
    with pytest.raises(ValueError):
        compare(trial("base", [1, 0, 0, 1]), c)


@pytest.mark.parametrize("schema", [True, 1.0])
def test_schema_requires_an_integer(schema: object) -> None:
    candidate = trial("new", [1, 1, 0, 1])
    candidate["schema"] = schema
    with pytest.raises(ValueError):
        compare(trial("base", [1, 0, 0, 1]), candidate)


def test_repeated_score_cannot_override_failure() -> None:
    with pytest.raises(ValueError):
        load_receipt('{"scores":{"allowed": 0, "allowed": 1}}')


def test_retained_evidence_must_match_the_verified_output() -> None:
    base = trial("base", [1, 0, 0, 1])
    candidate = trial("new", [1, 1, 0, 1])
    row = candidate["rows"][1]
    row.update(synthetic_output={"answer": "changed"}, output_hash="0" * 64)
    with pytest.raises(ValueError):
        compare(base, candidate)
    del row["output_hash"]
    with pytest.raises(ValueError):
        compare(base, candidate)


def test_missing_evidence_is_never_a_gain() -> None:
    base = trial("base", [1, 0, 0, 1])
    c = trial("new", [1, 1, 0, 1])
    c["rows"][2]["scores"]["quality"] = None
    assert compare(base, c)["decision"] == "inconclusive"
    c["rows"].pop()
    with pytest.raises(ValueError):
        compare(base, c)
    with pytest.raises(ValueError):
        compare(base, base)
