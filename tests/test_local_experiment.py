"""Exercise real Langfuse Lite in an isolated process with disposable data."""

import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from local_experiment import (
    Study,
    read_pages,
    validate_study,
    verify_items,
    verify_payload,
    verify_scores,
)

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.unit
@pytest.mark.parametrize(
    ("field", "bad"),
    [
        ("id", 123),
        ("slice", 2),
        ("id", " "),
        ("slice", ""),
        ("group", "protect"),
        ("metadata", {"code": "example"}),
    ],
)
def test_invalid_manifest_fails_before_a_run(field: str, bad: object) -> None:
    case = dict(id="usual", group="goal", slice="regular", input={}, target={})
    study = Study(
        "toy",
        "correct",
        "v1",
        ("supported",),
        ({**case, field: bad},),
        lambda *_: {"quality": 1, "supported": 1},
    )
    with pytest.raises(ValueError):
        validate_study(study, {"regular": lambda x: x})


@pytest.mark.unit
@pytest.mark.parametrize(
    "field",
    ["trace_id", "id", "experiment_item_id", "experiment_id", "experiment_dataset_id"],
)
def test_verified_item_must_name_the_scored_task(field: str) -> None:
    item = {
        "trace_id": "t",
        "id": "task",
        "experiment_item_id": "case",
        "experiment_id": "run",
        "experiment_dataset_id": "set",
    }
    row = {"trace": "t", "observation": "task", "dataset_item": "case"}
    verify_items([item], [row], "run", "set")
    with pytest.raises(ValueError):
        verify_items([{**item, field: "other"}], [row], "run", "set")


@pytest.mark.unit
@pytest.mark.parametrize("raw", ['{"n":false}', '{"n":0.0}', '{"n":1}'])
def test_provider_payload_keeps_json_types(raw: str) -> None:
    assert verify_payload('{"n":0}', {"n": 0}) == {"n": 0}
    with pytest.raises(ValueError):
        verify_payload(raw, {"n": 0})


@pytest.mark.unit
@pytest.mark.parametrize("repeat", [False, True])
def test_cursor_pagination_preserves_filters_and_prevents_loops(repeat: bool) -> None:
    cursors: list[str | None] = []

    def fetch(*, trace_id: str, cursor: str | None) -> SimpleNamespace:
        assert trace_id == "wanted"
        cursors.append(cursor)
        assert len(cursors) <= 2
        more = not cursor or repeat
        return SimpleNamespace(
            data=[] if not cursor else ["last"],
            meta=SimpleNamespace(cursor="next" if more else None),
        )

    if repeat:
        with pytest.raises(ValueError, match="cursor"):
            read_pages(fetch, trace_id="wanted")
    else:
        assert read_pages(fetch, trace_id="wanted") == ["last"]
    assert cursors == [None, "next"]


@pytest.mark.integration
def test_experiment_roundtrip() -> None:
    run = subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            str(ROOT / "skills/build-evals/scripts/local_experiment.py"),
        ],
        text=True,
        check=True,
        capture_output=True,
        timeout=50,
        env={
            "LANGFUSE_BASE_URL": "https://invalid.invalid",
            "LANGFUSE_TRACING_ENABLED": "false",
        },
    )
    result = json.loads(run.stdout)
    assert result["verified"]
    assert result["expected"] == ["x", "y"]
    assert {r["id"]: r["scores"]["quality"] for r in result["rows"]} == {"x": 1, "y": 0}
    assert all(r["scores"]["in_range"] for r in result["rows"])
    assert len({r["trace"] for r in result["rows"]}) == 2


@pytest.mark.unit
@pytest.mark.parametrize(
    "field", ["subject", "value", "name", "project_id", "environment"]
)
def test_mislinked_score_blocks_verification(field: str) -> None:
    score = {
        "value": 1.0,
        "name": "quality",
        "subject": {"id": "ob", "trace_id": "t", "kind": "observation"},
        "project_id": "local",
        "environment": "synthetic-eval",
        "id": "s",
    }
    assert verify_scores([score], "t", "ob", {"quality": 1}) == {"quality": "s"}
    with pytest.raises(ValueError):
        verify_scores([{**score, "value": True}], "t", "ob", {"quality": 1})
    with pytest.raises(ValueError):
        verify_scores([{**score, field: None}], "t", "ob", {"quality": 1})
    with pytest.raises(ValueError):
        verify_scores([score, score], "t", "ob", {"quality": 1})
    with pytest.raises(ValueError):
        verify_scores([], "t", "ob", {"quality": 1})
