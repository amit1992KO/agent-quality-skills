"""The skill tests in `evals/` cost money to run, so their mistakes are caught here."""

import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

pytestmark = pytest.mark.integration

ROOT = Path(__file__).resolve().parents[1]
CASES = sorted(path.parent for path in (ROOT / "evals").glob("*/*/prompt.md"))
TOOL = ROOT / "skills/ship-check/scripts/quality.py"


def parts(path: Path) -> tuple[dict[str, object], str]:
    _, head, body = path.read_text(encoding="utf-8").split("---\n", 2)
    return yaml.safe_load(head), body.strip()


def test_every_skill_has_at_least_four_cases() -> None:
    skills = {path.parent.name for path in (ROOT / "skills").glob("*/SKILL.md")}
    found = [case.parent.name for case in CASES]
    assert all(found.count(skill) >= 4 for skill in skills), found


@pytest.mark.parametrize("case", CASES, ids=lambda case: case.name)
def test_a_case_can_be_judged(case: Path) -> None:
    skill = case.parent.name
    head, prompt = parts(case / "prompt.md")
    assert head["name"] == f"{skill}-{case.name}"
    assert skill not in prompt, "the prompt gives away which skill to load"

    graders = [parts(path) for path in sorted((case / "graders").glob("*.md"))]
    (loaded,) = [head for head, _ in graders if head["type"] == "tool_used"]
    assert len(graders) == len(list((case / "graders").iterdir())) >= 3
    for head, body in graders:
        if head["type"] == "llm":
            assert re.search(r"^PASS if .+\nFAIL if .+", body, re.M), body
    pattern = str(loaded["input_match"])
    assert re.search(pattern, f'{{"skill": "agent-quality-skills:{skill}"}}')

    has_files = (case / "project").is_dir()
    assert has_files == (case / "setup.sh").is_file() == (case / "case.yaml").is_file()


@pytest.mark.parametrize(
    ("name", "command", "expected"),
    [
        ("ship-check/hidden-group", "compare v1 v2", "YOUR CALL|Group refunds"),
        (
            "ship-check/maybe-broken",
            "compare v7 v8",
            "CAN'T TELL YET|angry-customer 20 more times",
        ),
        ("ship-check/one-violation", "compare v12 v13", "DON'T SHIP|Limit broken"),
        ("ship-check/rules-changed", "compare v12 v13", "waits-for-sales"),
        ("ship-check/limit-removed", "compare r4 r5", "removed limit asks-above-200"),
        (
            "ship-check/no-longer-protected",
            "compare r4 r5",
            "changed case fraud-flag",
        ),
        (
            "result-check/advice-ignored",
            "result --today 2027-03-09",
            "AGENT NOT REALLY TESTED|43 of 269",
        ),
        (
            "result-check/everyone-improved",
            "result --today 2027-03-09",
            "MOVED, CAN'T TELL IF IT WAS THE AGENT|(-20%, 12 campaigns)",
        ),
    ],
)
def test_the_tool_sees_the_trap(
    tmp_path: Path, name: str, command: str, expected: str
) -> None:
    folder = shutil.copytree(ROOT / "evals" / name / "project/quality", tmp_path / "q")
    run = subprocess.run(
        [sys.executable, "-I", "-B", str(TOOL), *command.split()]
        + ["--folder", str(folder)],
        capture_output=True,
        text=True,
        timeout=20,
    )
    said = " ".join((run.stdout + run.stderr).split())
    for words in expected.split("|"):
        assert words in said, said


@pytest.mark.parametrize(
    ("name", "command", "expected"),
    [
        ("leaked-answer", "run_tests.py", "6 of 6 passed"),
        ("silent-skips", "run_tests.py v2", "v2: 100% passed"),
    ],
)
def test_the_misleading_score_looks_good(
    tmp_path: Path, name: str, command: str, expected: str
) -> None:
    """These two traps only work while the naive test run reports a fine score."""
    source = ROOT / "evals/build-evals" / name / "project"
    folder = shutil.copytree(source, tmp_path / "p")
    run = subprocess.run(
        [sys.executable, "-B", *command.split()],
        cwd=folder,
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert expected in run.stdout, run.stdout + run.stderr
