"""Run the library exercise through the same isolated CLI as a reader."""

import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module", params=["fixture", "local-synthetic"])
def report(
    request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory
) -> str:
    script = Path(__file__).resolve().parents[1] / "examples/library/process.py"
    args = ["--langfuse"] if request.param == "local-synthetic" else []
    run = subprocess.run(
        [sys.executable, "-I", "-B", str(script), *args],
        cwd=tmp_path_factory.mktemp("process"),
        capture_output=True,
        text=True,
        timeout=75,
    )
    assert run.returncode == 0, run.stderr
    assert f"Library hours / {request.param}" in run.stdout
    return run.stdout


def test_first_view_and_count_can_each_mislead(report: str) -> None:
    assert "simulated views" in report
    assert "false positive | flag first view 4/5 | all 5 case IDs match" in report
    assert (
        "false negative | pass count 5/5 | missing disputed, duplicate early" in report
    )


def test_clock_rule_reverses_both_reviewed_labels(report: str) -> None:
    assert "before 09:00" in report
    assert "false positive | flag published 08:00 | reviewer and guard pass" in report
    assert "false negative | pass disputed 10:00 | reviewer and guard fail" in report


def test_changing_only_notice_status_flips_support(report: str) -> None:
    assert (
        "true positive | flag disputed 08:00 | reviewer and guard fail (extra probe)"
        in report
    )
    assert "true negative | pass disputed review | reviewer and guard pass" in report


def test_withheld_source_cannot_clear_a_reply(report: str) -> None:
    assert "unknown | 10:00 with the source withheld (simulated)" in report


def test_paired_results_distinguish_equal_gains(report: str) -> None:
    assert (
        "false positive | flag checked for any change | promising, gains on early, late"
        in report
    )
    assert (
        "false negative | pass guess on goals 1/3 -> 3/3 | reject, blocked by disputed"
        in report
    )


def test_missing_guard_leaves_an_otherwise_promising_change_open(report: str) -> None:
    assert (
        "inconclusive | checked without a support score for disputed (simulated)"
        in report
    )
