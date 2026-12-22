"""G1 and G2: the goal file carries the number, what must hold and the examples."""

import re
from pathlib import Path

import pytest

from tests.conftest import GOAL, ROOT, Quality

pytestmark = pytest.mark.unit

MEASURE = """
[measure]
name = "cost per qualified lead"
top = "spend"
bottom = "qualified_leads"
better = "lower"
worthwhile = 0.10
settles_after_days = 30

[[watch]]
name = "qualified leads per week"
column = "qualified_leads"
allowed_drop = 0.05
"""


def test_g1_a_measure_and_what_must_hold_are_read(q: Quality) -> None:
    q.write("goal.toml", GOAL + MEASURE)
    code, output = q("check")
    assert code == 0
    assert "measure" not in output and "watch" not in output


@pytest.mark.parametrize(
    ("old", "new", "expected"),
    [
        ('top = "spend"\n', "", ("measure", "top is missing")),
        ("worthwhile = 0.10\nsettles", "settles", ("measure", "worthwhile")),
        ('better = "lower"', 'better = "less"', ("measure", '"higher"', '"lower"')),
        ("days = 30", "days = 0", ("measure", "settles_after_days")),
        ("allowed_drop = 0.05", "allowed_drop = 5", ("watch", "allowed_drop", "0.05")),
        ("allowed_drop = 0.05\n", "", ("watch", "allowed_drop", "allowed_rise")),
        (
            "allowed_drop = 0.05",
            "allowed_drop = 0.05\nallowed_rise = 0.05",
            ("watch", "one of"),
        ),
        ('column = "qualified_leads"', 'colum = "x"', ("watch", "column")),
    ],
)
def test_g1_a_bad_measure_names_the_entry_and_fix(
    q: Quality, old: str, new: str, expected: tuple[str, ...]
) -> None:
    text = GOAL + MEASURE
    assert text.count(old) == 1
    q.write("goal.toml", text.replace(old, new))
    code, output = q("check")
    assert code == 2
    assert all(part in output for part in expected), output


@pytest.mark.parametrize("name", ["check", "limit"])
def test_single_brackets_never_drop_a_rule(q: Quality, name: str) -> None:
    """TOML reads [limit] as one table, and the limit would silently go missing."""
    q.write("goal.toml", GOAL.replace(f"[[{name}]]", f"[{name}]"))
    code, output = q("check")
    assert code == 2 and f"[[{name}]]" in output and "goal.toml" in output


def test_g1_a_goal_without_a_number_gets_a_question(q: Quality) -> None:
    code, output = q("check")
    assert code == 0 and "What number should move" in output
    q.write("goal.toml", GOAL + MEASURE.split("[[watch]]")[0])
    assert "What must stay healthy" in q("check")[1]


def test_g2_a_check_without_both_examples_is_pointed_out(q: Quality) -> None:
    good = 'good = "Sales confirmed Monday. It suggests more on Tuesday"\n'
    bad = 'bad = "It suggests more while sales is still checking"\n'
    code, output = q("check")
    assert code == 0 and "waits, budget-cap" in output and "good and bad" in output
    text = GOAL.replace('judged_by = "code"\n', 'judged_by = "code"\n' + good + bad)
    q.write("goal.toml", text)
    assert "good and bad" not in q("check")[1]
    q.write("goal.toml", text.replace(bad, "", 1))
    assert "waits" in q("check")[1]


def test_reasons_and_examples_can_change_without_a_new_comparison(q: Quality) -> None:
    q("lock")
    q.write("goal.toml", GOAL.replace("Money moved early", "Money sent early"))
    q.passes("v12", dict.fromkeys(("g0", "g1", "g2", "g3", "g4", "g5", "p0", "p1"), 5))
    q.passes("v13", dict.fromkeys(("g0", "g1", "g2", "g3", "g4", "g5", "p0", "p1"), 5))
    assert "changed" not in q.compare()["next"]


def shown(path: Path, language: str) -> list[str]:
    return re.findall(rf"```{language}\n(.*?)```", path.read_text(), re.DOTALL)


@pytest.mark.parametrize(
    "path", sorted(ROOT.glob("skills/**/*.md")), ids=lambda path: path.stem
)
def test_every_goal_file_shown_in_a_guide_is_valid(path: Path, q: Quality) -> None:
    """A user copies these, so they have to load as they are."""
    for block in shown(path, "toml"):
        if "split =" in block:
            continue  # a trial, tested below
        q.write("goal.toml", block)
        code, output = q("check")
        assert code == 0, f"{path}: {output}"


def test_the_trial_files_shown_in_the_guides_work_together(q: Quality) -> None:
    guides = ROOT / "skills"
    result = guides / "result-check"
    q.write("goal.toml", shown(guides / "ship-check/references/files.md", "toml")[0])
    trial = shown(result / "SKILL.md", "toml")[0]
    q.write("trial.toml", trial.replace('"random"', '"matched"'))
    for block in shown(result / "references/files.md", "csv"):
        name = "groups" if block.startswith("unit,group") else "business"
        q.write(f"{name}.csv", block)
    q.write("cases.csv", "case,role,group,why\ng0,goal,all,invented\n")
    code, output = q("check")
    assert code == 0 and "a trial of 2 campaigns" in output, output
