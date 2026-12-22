"""Run the library exercise through the same isolated CLI as a reader."""

import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from examples.library import demo, process  # noqa: E402

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module", params=["fixture", "local-synthetic"])
def report(
    request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory
) -> str:
    script = ROOT / "examples/library/process.py"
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


def test_unnecessary_referral_is_supported_but_wrong(report: str) -> None:
    assert (
        "regular on early | published 08:00, reply review | quality=0, supported=1"
        in report
    )


def test_withheld_source_cannot_clear_a_reply(report: str) -> None:
    assert "unknown | 10:00 with the source withheld (simulated)" in report


@pytest.mark.parametrize(
    ("revision", "case", "score", "wrong"),
    [
        ("guess", "disputed", "supported", 1),
        ("regular", "early", "supported", 0),
        ("regular", "early", "quality", 1),
    ],
)
def test_saved_scores_must_match_the_reviewers_labels(
    revision: str, case: str, score: str, wrong: int
) -> None:
    runs = demo.run_study()
    demo.index(runs[revision])[case]["scores"][score] = wrong
    with pytest.raises(ValueError, match="reviewer"):
        process.evaluation(runs["regular"], runs["guess"], runs["checked"])


def test_paired_results_distinguish_equal_gains(report: str) -> None:
    assert (
        "false positive | flag checked for any change"
        " | safe to trial, gains on early, late" in report
    )
    assert (
        "false negative | pass guess on goals 1/3 -> 3/3"
        " | don't ship, blocked by disputed" in report
    )


def test_missing_guard_leaves_an_otherwise_promising_change_open(report: str) -> None:
    assert (
        "can't tell yet | checked without a support score for disputed (simulated)"
        in report
    )


def test_unknowns_suspend_classification_but_preserve_known_harm(
    capsys: pytest.CaptureFixture[str],
) -> None:
    runs = demo.run_study()
    demo.index(runs["checked"])["disputed"]["scores"]["supported"] = None
    demo.index(runs["guess"])["early"]["scores"]["supported"] = None
    process.improvement(runs["regular"], runs["guess"], runs["checked"])
    output = capsys.readouterr().out
    assert "can't tell yet | checked with missing scores for disputed" in output
    assert all(
        line.strip().startswith("can't tell yet |")
        for line in output.splitlines()
        if "checked" in line
    )
    assert "pass guess on goals 1/3 -> 3/3 | don't ship, blocked by disputed" in output


def test_reordering_variants_preserves_the_baseline_in_both_examples(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(demo, "VARIANTS", dict(reversed(demo.VARIANTS.items())))
    monkeypatch.setattr(sys, "argv", ["example"])
    demo.main()
    process.main()
    output = capsys.readouterr().out
    assert "SAFE TO TRIAL   regular -> checked" in output
    assert "flag checked for any change | safe to trial, gains on early, late" in output
