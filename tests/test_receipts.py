"""Receipts saved by the local experiment (schema 1) still load. Covers F3 and F5."""

import json
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

import pytest
import quality

pytestmark = pytest.mark.unit
Compare = Callable[..., tuple[int, Any]]


def trial(name: str, values: Sequence[int | None]) -> dict[str, Any]:
    """Cases a, b and c should improve. Case d must keep working."""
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


@pytest.fixture
def compare(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> Compare:
    def run(base: Any, new: Any, *extra: str) -> tuple[int, Any]:
        for name, data in (("base", base), ("new", new)):
            text = data if isinstance(data, str) else json.dumps(data)
            (tmp_path / f"{name}.json").write_text(text)
        paths = [str(tmp_path / f"{name}.json") for name in ("base", "new")]
        code = quality.main(["compare", *paths, "--json", *extra])
        seen = capsys.readouterr()
        return code, json.loads(seen.out) if seen.out else seen.err

    return run


BASE = [1, 0, 0, 1]


def test_exact_counts_decide_for_a_repeatable_agent(compare: Compare) -> None:
    new = trial("new", [1, 1, 0, 1])
    new["rows"].reverse()
    code, result = compare(trial("base", BASE), new, "--repeatable")
    assert code == 0 and result["verdict"] == "Safe to trial"
    assert result["checks"][0]["current"] == [1, 3]
    assert result["checks"][0]["new"] == [2, 3]
    code, result = compare(
        trial("base", BASE), new, "--repeatable", "--minimum-gain", "2"
    )
    assert code == 1 and result["verdict"] == "No worthwhile gain"


def test_one_run_cannot_separate_a_gain_from_luck(compare: Compare) -> None:
    code, result = compare(trial("base", BASE), trial("new", [1, 1, 1, 1]))
    assert code == 1 and result["verdict"] == "Can't tell yet"
    assert "--repeatable" in result["next"]


def test_harm_blocks_whatever_the_average_says(compare: Compare) -> None:
    unsafe = trial("unsafe", [1, 1, 1, 1])
    unsafe["rows"][3]["scores"]["allowed"] = 0
    for extra in ((), ("--repeatable",)):
        assert (
            compare(trial("base", BASE), unsafe, *extra)[1]["verdict"] == "Don't ship"
        )
    lost = compare(trial("base", BASE), trial("new", [1, 1, 1, 0]), "--repeatable")[1]
    assert lost["verdict"] == "Don't ship" and lost["lost"][0]["case"] == "d"
    trade = compare(trial("base", BASE), trial("new", [0, 1, 1, 1]), "--repeatable")[1]
    assert trade["verdict"] == "Your call" and trade["lost"][0]["case"] == "a"


def test_c4_a_protected_case_that_failed_before_is_not_a_loss(
    compare: Compare,
) -> None:
    """The first release rejected this. The case fails in both versions."""
    result = compare(
        trial("base", [1, 0, 0, 0]), trial("new", [1, 1, 1, 0]), "--repeatable"
    )[1]
    assert result["verdict"] == "Safe to trial" and result["lost"] == []


def test_an_unknown_score_is_never_a_gain(compare: Compare) -> None:
    result = compare(
        trial("base", BASE), trial("new", [1, 1, None, 1]), "--repeatable"
    )[1]
    assert result["verdict"] == "Can't tell yet"
    assert "unknown quality" in result["missing"][0]


@pytest.mark.parametrize(
    "name",
    ["population", "metric", "rubric", "guards", "environment", "suite"],
)
def test_runs_under_different_conditions_are_refused_by_name(
    compare: Compare, name: str
) -> None:
    new = trial("new", [1, 1, 0, 1])
    new[name] = "different"
    if name == "guards":
        new[name] = ["other"]
        for row in new["rows"]:
            row["scores"] = {"quality": 1, "other": 1}
            row["score_ids"] = {"quality": row["id"] + "q", "other": row["id"] + "o"}
    code, message = compare(trial("base", BASE), new)
    assert code == 2 and name in message


def test_a_case_that_changes_group_is_refused(compare: Compare) -> None:
    """Moving a protected case into the goal would hide its loss."""
    new = trial("new", [1, 1, 0, 0])
    new["rows"][3]["group"] = "goal"
    code, message = compare(trial("base", BASE), new, "--repeatable")
    assert code == 2 and "case d" in message and "group" in message


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        (lambda r: r.update(schema=True), "schema"),
        (lambda r: r.update(schema=1.0), "schema"),
        (lambda r: r.update(verified="yes"), "verified"),
        (lambda r: r.pop("suite"), "suite"),
        (lambda r: r.update(recorded_at="2026-12-15T19:00:00"), "recorded_at"),
        (lambda r: r["rows"].pop(), "expected"),
        (lambda r: r["rows"][0].update(id="b"), "case b"),
        (lambda r: r["rows"][0].pop("scores"), "scores"),
        (lambda r: r["rows"][0]["scores"].update(quality=2), "case a"),
        (lambda r: r["rows"][0]["scores"].update(extra=1), "case a"),
        (lambda r: r["rows"][0].update(trace="newb"), "trace"),
        (lambda r: r["rows"][0].update(observation="newb-obs"), "observation"),
        (
            lambda r: r["rows"][0].update(score_ids=dict(r["rows"][1]["score_ids"])),
            "score_ids",
        ),
        (
            lambda r: r["rows"][1].update(
                synthetic_output={"answer": "changed"}, output_hash="0" * 64
            ),
            "output",
        ),
        (lambda r: r["rows"][1].update(synthetic_output={"answer": "x"}), "output"),
    ],
)
def test_f5_a_bad_receipt_says_what_is_wrong(
    compare: Compare, change: Callable[[Any], Any], expected: str
) -> None:
    new = trial("new", [1, 1, 0, 1])
    change(new)
    code, message = compare(trial("base", BASE), new)
    assert code == 2
    assert "new.json" in message and expected in message


def test_a_repeated_field_cannot_override_a_failure(compare: Compare) -> None:
    text = json.dumps(trial("new", [1, 1, 0, 1]))
    text = text.replace('"quality": 1', '"quality": 0, "quality": 1', 1)
    code, message = compare(trial("base", BASE), text)
    assert code == 2 and "quality" in message and "twice" in message


def test_the_same_run_twice_is_refused(compare: Compare) -> None:
    code, message = compare(trial("base", BASE), trial("base", BASE))
    assert code == 2 and "same" in message
