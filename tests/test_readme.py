"""The answers shown in the README are what the tool prints, not an artist's view."""

import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tests.conftest import ROOT

pytestmark = pytest.mark.integration

TOOL = ROOT / "skills/ship-check/scripts/quality.py"
README = (ROOT / "README.md").read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("heading", "folder", "command"),
    [
        ("What a verdict looks like", "examples/library", "compare regular guess"),
        (
            "What a result looks like",
            "evals/result-check/everyone-improved/project",
            "result --today 2027-06-01",
        ),
    ],
)
def test_the_answers_shown_are_real(
    tmp_path: Path, heading: str, folder: str, command: str
) -> None:
    section = README.split(f"## {heading}\n")[1].split("\n## ")[0]
    shown = re.search(r"```text\n(.*?)```", section, re.S)
    assert shown is not None
    copy = shutil.copytree(ROOT / folder / "quality", tmp_path / "quality")
    run = subprocess.run(
        [sys.executable, "-I", "-B", str(TOOL), *command.split()]
        + ["--folder", str(copy)],
        capture_output=True,
        text=True,
        timeout=20,
    )
    printed = run.stdout.splitlines()
    for line in shown[1].splitlines():
        assert line in printed, f"{line!r} isn't in:\n{run.stdout}"
