"""Both runtimes must reach the same verdicts for the same invented cases."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from tests.conftest import ROOT

LIBRARY = ROOT / "examples/library"


@pytest.mark.integration
@pytest.mark.parametrize("args", [[], ["--langfuse"]])
def test_c8_the_demo_blocks_the_shortcut_and_accepts_the_careful_rule(
    args: list[str], tmp_path: Path
) -> None:
    out = tmp_path / "library"
    command = [sys.executable, "-I", "-B", str(LIBRARY / "demo.py"), *args]
    command += ["--out", str(out)]
    proc = subprocess.run(
        command, cwd=tmp_path, capture_output=True, text=True, timeout=75
    )
    assert proc.returncode == 0, proc.stderr
    trusts_every_notice, needs_a_published_one = proc.stdout.split("regular -> ")[1:]
    assert "DON'T SHIP   regular -> guess" in proc.stdout
    assert "case disputed, run 1" in trusts_every_notice
    assert "SAFE TO TRIAL   regular -> checked" in proc.stdout
    assert "2 of 6 runs -> 6 of 6" in needs_a_published_one

    # The files a reader opens in the repository are the ones the agent produced.
    saved = sorted(p.relative_to(LIBRARY) for p in LIBRARY.glob("quality/*/*.csv"))
    assert len(saved) == 3
    for path in saved:
        assert (out / path).read_text() == (LIBRARY / path).read_text()
    for name in ("002-regular-to-guess.json", "003-regular-to-checked.json"):
        fresh, kept = (
            json.loads((place / "quality/decisions" / name).read_text())["result"]
            for place in (out, LIBRARY)
        )
        assert fresh.pop("sources") != kept.pop("sources")
        assert fresh == kept
    for receipt in out.glob("receipts/*/*.json"):
        data = json.loads(receipt.read_text())
        assert data["verified"] is True and len(data["rows"]) == 5
        assert data["environment"] == ("local-synthetic" if args else "fixture")

    before = {p: p.read_bytes() for p in out.rglob("*.*") if p.is_file()}
    retry = subprocess.run(command, cwd=tmp_path, capture_output=True, timeout=10)
    assert retry.returncode != 0
    assert before == {p: p.read_bytes() for p in out.rglob("*.*") if p.is_file()}


@pytest.mark.integration
def test_reading_the_saved_example_changes_nothing(tmp_path: Path) -> None:
    """The README sends new users here, so their checkout has to stay clean."""
    folder = LIBRARY / "quality"
    before = {p: p.read_bytes() for p in folder.rglob("*") if p.is_file()}
    tool = ROOT / "skills/ship-check/scripts/quality.py"
    run = subprocess.run(
        [sys.executable, "-I", "-B", str(tool), "compare", "regular", "checked"]
        + ["--folder", "examples/library/quality"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert run.returncode == 0 and run.stdout.startswith("SAFE TO TRIAL")
    assert before == {p: p.read_bytes() for p in folder.rglob("*") if p.is_file()}
