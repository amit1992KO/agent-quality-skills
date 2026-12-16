"""Both runtimes must reach the same decisions for the same invented cases."""

import json
import subprocess
import sys
from pathlib import Path

import pytest


@pytest.mark.integration
@pytest.mark.parametrize("args", [[], ["--langfuse"]])
def test_example_decisions(args: list[str], tmp_path: Path) -> None:
    demo = Path(__file__).resolve().parents[1] / "examples/library/demo.py"
    directory = tmp_path / "receipts"
    proc = subprocess.run(
        [sys.executable, "-I", "-B", str(demo), *args, "--out", str(directory)],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=75,
    )
    assert proc.returncode == 0, proc.stderr
    assert "reject" in proc.stdout and "promising" in proc.stdout
    results = json.loads((directory / "decisions.json").read_text())
    expected = json.loads((demo.parent / "result.json").read_text())
    assert [
        {k: v for k, v in row.items() if k != "experiments"} for row in results
    ] == expected
    for change in results:
        assert change["goal"] == {"total": 3, "before": 1, "after": 3}
        assert change["gains"] == ["early", "late"]
    unsafe, supported = results
    assert unsafe["decision"] == "reject" and unsafe["blocked"] == ["disputed"]
    assert supported["decision"] == "promising" and supported["blocked"] == []
    assert unsafe["by_guard"]["supported"]["introduced"] == ["disputed"]
    assert supported["by_guard"]["supported"]["candidate_failures"] == []
    for variant in ("regular", "guess", "checked"):
        receipt = json.loads((directory / f"{variant}.json").read_text())
        assert receipt["verified"] is True
        assert len(receipt["rows"]) == 5
        assert receipt["environment"] == ("local-synthetic" if args else "fixture")
    retry = subprocess.run(
        [sys.executable, "-I", "-B", str(demo), "--out", str(directory)],
        cwd=tmp_path,
        capture_output=True,
        timeout=10,
    )
    assert retry.returncode != 0
    assert json.loads((directory / "decisions.json").read_text()) == results
