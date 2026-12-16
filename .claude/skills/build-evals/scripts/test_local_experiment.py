"""Exercise real Langfuse Lite in an isolated process with disposable data."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from local_experiment import verify_scores


@pytest.mark.integration
def test_experiment_roundtrip() -> None:
    run = subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            str(Path(__file__).with_name("local_experiment.py")),
        ],
        text=True,
        check=True,
        capture_output=True,
        timeout=50,
        env={
            **os.environ,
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
