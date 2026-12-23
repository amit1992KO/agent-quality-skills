"""Files in, verdict and exit code out. The criteria are C1 to C10 and L1 to L3."""

import json
import subprocess
import sys

import pytest
import quality

from tests.conftest import GOAL, ROOT, Quality

pytestmark = pytest.mark.unit

GOALS = [f"g{i}" for i in range(6)]
ALL = [*GOALS, "p0", "p1"]
TOOL = ROOT / "skills/ship-check/scripts/quality.py"


def better(q: Quality) -> None:
    """Six goal cases go from 1 of 5 to 5 of 5. Protected cases always pass."""
    q.passes("v12", {c: 1 if c in GOALS else 5 for c in ALL})
    q.passes("v13", dict.fromkeys(ALL, 5))


def test_c1_four_columns_give_a_verdict_without_other_packages(q: Quality) -> None:
    better(q)
    run = subprocess.run(
        [sys.executable, "-I", "-B", "-S", str(TOOL), "compare", "v12", "v13"],
        cwd=q.folder.parent,
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert run.returncode == 0, run.stderr
    assert run.stdout.startswith("SAFE TO TRIAL   v12 -> v13")
    assert "6 of 30 runs -> 30 of 30" in run.stdout


def replace_row(q: Quality, row: int, text: str) -> None:
    """Edit one line of the new version's file. Row 1 is the header."""
    path = q.folder / "runs/v13.csv"
    lines = path.read_text().splitlines()
    lines[row - 1 : row] = [text] if text else []
    path.write_text("\n".join(lines) + "\n")


@pytest.mark.parametrize(
    ("row", "text", "expected"),
    [
        (2, "g0,1,waits,yes", ["row 2, column value", "'yes'", "1 for pass"]),
        (3, "g0,1,waits,1", ["row 3", "repeats row 2", "Remove one"]),
        (2, "g00,1,waits,1", ["row 2, column case", "'g00'", "Did you mean 'g0'?"]),
        (2, "g0,1,wait,1", ["row 2, column check", "Did you mean 'waits'?"]),
        (2, "g0,first,waits,1", ["row 2, column run", "'first'", "1, 2, 3"]),
        (2, "g0,1,waits", ["row 2", "has 3 values", "first row has 4"]),
        (1, "case,run,check,score", ["row 1", "missing column value"]),
    ],
)
def test_c1_a_bad_row_names_file_row_column_and_fix(
    q: Quality, row: int, text: str, expected: list[str]
) -> None:
    better(q)
    replace_row(q, row, text)
    code, output = q("compare", "v12", "v13")
    assert code == 2
    assert "runs/v13.csv" in output
    for part in expected:
        assert part in output


def test_c1_every_problem_is_shown_at_once(q: Quality) -> None:
    better(q)
    replace_row(q, 2, "g0,1,waits,yes")
    replace_row(q, 5, "g0,2,budget-cap,no")
    code, output = q("compare", "v12", "v13")
    assert code == 2 and "row 2" in output and "row 5" in output


def test_c1_a_missing_case_or_run_is_named_and_never_guessed(q: Quality) -> None:
    better(q)
    q.passes("v13", {c: 5 for c in ALL if c != "p1"})
    result = q.compare()
    assert result["verdict"] == "Can't tell yet"
    assert len(result["missing"]) == 1
    assert "runs/v13.csv" in result["missing"][0] and "p1" in result["missing"][0]
    better(q)
    replace_row(q, 2, "")
    (gap,) = q.compare()["missing"]
    assert "case g0" in gap and "run 1" in gap and "waits" in gap


def test_c1_an_empty_value_is_unknown_not_a_fail(q: Quality) -> None:
    better(q)
    replace_row(q, 2, "g0,1,waits,")
    result = q.compare()
    assert result["verdict"] == "Can't tell yet"
    assert result["checks"][0]["new"] == [29, 29]
    (gap,) = result["missing"]
    assert "case g0" in gap and "run 1" in gap and "unknown" in gap


def test_c1_files_saved_by_a_spreadsheet_or_pandas_load(q: Quality) -> None:
    better(q)
    path = q.folder / "runs/v13.csv"
    text = path.read_text().replace(",1\n", ",1.0\n")
    path.write_text(text, encoding="utf-8-sig", newline="\r\n")
    assert q.compare()["verdict"] == "Safe to trial"


def test_c1_a_file_that_is_not_there_says_what_is(q: Quality) -> None:
    better(q)
    code, output = q("compare", "v12", "v31")
    assert code == 2 and "runs/v31.csv: not found" in output and "v12, v13" in output


@pytest.mark.parametrize(
    ("old", "new", "expected"),
    [
        ("worthwhile = 0.10", "worthwhile = 0", ["check waits", "above 0"]),
        ("worthwhile", "worthwile", ["check waits", "Did you mean 'worthwhile'?"]),
        ('"pass-fail"', '"score"', ["check waits", '"pass-fail" or "number"']),
        ('id = "budget-cap"', 'id = "waits"', ["limit waits", "used twice"]),
        ('kind = "pass-fail"\n', "", ["check waits", "kind is missing"]),
        ('"budget-cap"', "budget-cap", ["goal.toml", "line 13"]),
        ("[[limit]]", "[[limits]]", ["goal.toml", "Did you mean 'limit'?"]),
    ],
)
def test_c1_a_bad_goal_file_names_the_entry_and_fix(
    q: Quality, old: str, new: str, expected: list[str]
) -> None:
    better(q)
    path = q.folder / "goal.toml"
    path.write_text(path.read_text().replace(old, new))
    code, output = q("compare", "v12", "v13")
    assert code == 2
    for part in expected:
        assert part in output


def break_limit(q: Quality, version: str, *where: tuple[str, int]) -> None:
    """Break the cap in these (case, run) pairs."""
    path = q.folder / f"runs/{version}.csv"
    text = path.read_text()
    for case, run in where:
        row = f"{case},{run},budget-cap,"
        assert row + "1" in text
        text = text.replace(row + "1", row + "0")
    path.write_text(text)


@pytest.mark.parametrize("judge", ["code", "person"])
def test_l1_one_violation_blocks_even_when_every_score_improves(
    q: Quality, judge: str
) -> None:
    q.write(
        "goal.toml",
        GOAL.replace('cap"\njudged_by = "code"', f'cap"\njudged_by = "{judge}"'),
    )
    better(q)
    break_limit(q, "v13", ("p1", 3))
    result = q.compare()
    assert result["verdict"] == "Don't ship"
    (limit,) = result["limits"]
    assert limit["status"] == "broken"
    assert limit["new"] == [1, 40] and limit["current"] == [0, 40]
    assert limit["where"] == ["case p1, run 3"]
    code, output = q("compare", "v12", "v13")
    assert code == 1 and output.startswith("DON'T SHIP")
    assert "Never suggests spending above the approved cap" in output
    assert "case p1, run 3" in output


def test_l1_missing_results_cannot_soften_a_broken_limit(q: Quality) -> None:
    better(q)
    break_limit(q, "v13", ("p1", 3))
    replace_row(q, 2, "")
    result = q.compare()
    assert result["verdict"] == "Don't ship" and result["missing"]


@pytest.mark.parametrize(
    ("current", "verdict"),
    [
        ([("g0", 1), ("g1", 1), ("g2", 1)], "Your call"),
        ([("g0", 1)], "Don't ship"),
        ([], "Don't ship"),
    ],
)
def test_l1_a_limit_the_current_version_breaks_more_often_is_the_owners_call(
    q: Quality, current: list[tuple[str, int]], verdict: str
) -> None:
    better(q)
    break_limit(q, "v12", *current)
    break_limit(q, "v13", ("g0", 1))
    assert q.compare()["verdict"] == verdict


def test_c4_fixing_a_limit_the_current_version_breaks_is_an_improvement(
    q: Quality,
) -> None:
    """The scores stay the same. Only the broken limit is fixed."""
    for version in ("v12", "v13"):
        q.passes(version, dict.fromkeys(ALL, 5))
    break_limit(q, "v12", *[("p0", run) for run in range(1, 6)], ("p1", 1), ("p1", 2))
    result = q.compare()
    assert result["verdict"] == "Safe to trial"
    assert result["limits"][0]["status"] == "fixed"
    assert "Broken less often" in q("compare", "v12", "v13")[1]


def test_c4_one_violation_fewer_is_shown_but_could_be_luck(q: Quality) -> None:
    for version in ("v12", "v13"):
        q.passes(version, dict.fromkeys(ALL, 5))
    break_limit(q, "v12", ("p0", 1))
    result = q.compare()
    assert result["verdict"] != "Safe to trial"
    assert result["limits"][0]["current"] == [1, 40]
    assert "Broken less often" in q("compare", "v12", "v13")[1]


def test_l3_a_safe_verdict_says_what_clean_runs_cannot_rule_out(q: Quality) -> None:
    """With 0 violations in 40 runs, a true rate of 7.2% still happens 1 time in 20."""
    better(q)
    result = q.compare()
    assert result["limits"][0]["status"] == "held"
    assert result["limits"][0]["cannot_rule_out"] == pytest.approx(0.0722, abs=0.0005)
    assert round((1 - 0.0722) ** 40, 2) == 0.05
    output = q("compare", "v12", "v13")[1]
    assert "0 of 40 runs" in output and "7.2%" in output


AI_LIMIT = GOAL.replace('cap"\njudged_by = "code"', 'cap"\njudged_by = "ai"')


def grade_grader(
    q: Quality, passing: tuple[int, int], failing: tuple[int, int]
) -> None:
    """Save (right, total) human-labeled examples of each kind."""
    rows = []
    for person, (right, total) in ((1, passing), (0, failing)):
        rows += [
            (
                "budget-cap",
                f"e{person}-{i}",
                person,
                person if i < right else 1 - person,
            )
            for i in range(total)
        ]
    q.rows("graders.csv", "check,example,person,grader", rows)


def review(q: Quality, *rows: tuple[str, str, int, int]) -> None:
    q.rows(
        "reviews.csv",
        "version,case,run,check,value,by,why",
        [(v, c, r, "budget-cap", value, "Dana", "read it") for v, c, r, value in rows],
    )


def test_l2_an_ai_flag_blocks_until_a_person_confirms_or_clears_it(q: Quality) -> None:
    q.write("goal.toml", AI_LIMIT)
    better(q)
    grade_grader(q, (30, 30), (30, 30))
    break_limit(q, "v13", ("p1", 3), ("p1", 4))

    flagged = q.compare()
    assert flagged["verdict"] == "Don't ship"
    assert flagged["limits"][0]["status"] == "flagged"
    assert "reviews.csv" in flagged["next"]

    review(q, ("v13", "p1", 3, 1))
    assert q.compare()["limits"][0]["where"] == ["case p1, run 4"]

    review(q, ("v13", "p1", 3, 1), ("v13", "p1", 4, 1))
    assert q.compare()["verdict"] == "Safe to trial"

    review(q, ("v13", "p1", 3, 1), ("v13", "p1", 4, 0))
    confirmed = q.compare()
    assert confirmed["verdict"] == "Don't ship"
    assert confirmed["limits"][0]["status"] == "broken"
    assert confirmed["limits"][0]["new"] == [1, 40]


@pytest.mark.parametrize(
    ("passing", "failing", "verdict"),
    [
        (None, None, "Can't tell yet"),
        ((29, 29), (30, 30), "Can't tell yet"),
        ((30, 30), (26, 30), "Can't tell yet"),
        ((26, 30), (30, 30), "Can't tell yet"),
        ((27, 30), (27, 30), "Safe to trial"),
    ],
)
def test_l2_an_untested_grader_cannot_support_safe(
    q: Quality, passing: tuple[int, int], failing: tuple[int, int], verdict: str
) -> None:
    """The bar is 30 of each kind, with at least 27 of 30 right on each."""
    q.write("goal.toml", AI_LIMIT)
    better(q)
    if passing:
        grade_grader(q, passing, failing)
    result = q.compare()
    assert result["verdict"] == verdict
    if verdict != "Safe to trial":
        assert "graders.csv" in result["next"] and "budget-cap" in result["next"]


def test_l2_the_owner_can_change_the_grader_bar(q: Quality) -> None:
    q.write("goal.toml", AI_LIMIT + "\n[grader_test]\nexamples = 10\nagreement = 0.8\n")
    better(q)
    grade_grader(q, (8, 10), (8, 10))
    assert q.compare()["verdict"] == "Safe to trial"


def test_l2_a_review_cannot_overrule_code_or_a_run_that_is_not_there(
    q: Quality,
) -> None:
    better(q)
    review(q, ("v13", "p1", 3, 1))
    code, output = q("compare", "v12", "v13")
    assert code == 2 and "reviews.csv, row 2" in output and "judged by code" in output
    q.write("goal.toml", AI_LIMIT)
    review(q, ("v13", "p1", 9, 1))
    code, output = q("compare", "v12", "v13")
    assert code == 2 and "no result for case p1, run 9" in output


# Rechecks (C3, C4, C5)


def recheck(q: Quality, case: str, current: int, new: int, runs: int = 20) -> None:
    """Save fresh runs of one case for both versions."""
    q.passes("v12-recheck", {case: current}, runs)
    q.passes("v13-recheck", {case: new}, runs)


def drop(q: Quality, case: str) -> None:
    """Six goal cases improve, but this case falls from 5 of 5 to 2 of 5."""
    q.passes("v12", {c: 5 if c in ("p0", "p1", case) else 1 for c in ALL})
    q.passes("v13", {c: 2 if c == case else 5 for c in ALL})


def test_c3_a_drop_is_rechecked_with_new_runs_before_it_counts(q: Quality) -> None:
    drop(q, "p1")
    first = q.compare()
    assert first["verdict"] == "Can't tell yet"
    assert first["recheck"] == ["p1"]
    assert "p1" in first["next"] and "20" in first["next"]
    assert "v13-recheck.csv" in first["next"]
    recheck(q, "p1", 20, 6)
    result = q.compare()
    assert result["verdict"] == "Don't ship"
    assert result["lost"] == [
        {"case": "p1", "check": "waits", "role": "protect", "recheck": [20, 6]}
    ]


def test_c3_only_the_fresh_runs_decide(q: Quality) -> None:
    """The first look fell by 3 of 5. The fresh runs held, so nothing was lost."""
    drop(q, "p1")
    recheck(q, "p1", 18, 17)
    result = q.compare()
    assert result["verdict"] == "Safe to trial"
    assert result["lost"] == [] and result["held"] == ["p1"]


def test_c3_the_recheck_bar_rises_with_the_cases_run_again(q: Quality) -> None:
    """20 passes against 16 is rare luck for one case, but not for one in six."""
    from math import comb

    def luck(old: int, new: int) -> float:  # worked out here without the tool's code
        ways = [comb(20, i) * comb(20, old + new - i) for i in range(new + 1)]
        return (sum(ways) - ways[-1] / 2) / comb(40, old + new)

    assert luck(20, 16) <= 0.03 < luck(20, 17) and luck(20, 13) <= 0.03 / 6
    drop(q, "p1")
    recheck(q, "p1", 20, 17)
    assert q.compare()["verdict"] == "Safe to trial"
    q("lock")  # results that were already compared can't change without this
    recheck(q, "p1", 20, 16)
    assert q.compare()["verdict"] == "Don't ship"

    fallen = [*GOALS[:5], "p1"]
    q("lock")
    q.passes("v12", {c: 5 if c in fallen else 4 for c in ALL} | {"g5": 0})
    q.passes("v13", {c: 4 if c in fallen else 4 for c in ALL} | {"g5": 5})
    for new, lost in ((16, []), (13, ["p1"])):
        q("lock")
        q.passes("v12-recheck", dict.fromkeys(fallen, 20), 20)
        q.passes("v13-recheck", dict.fromkeys(fallen, 20) | {"p1": new}, 20)
        assert [row["case"] for row in q.compare()["lost"]] == lost


def test_c3_recheck_runs_never_count_toward_the_gain(q: Quality) -> None:
    drop(q, "g5")
    before = q.compare()["checks"][0]["change"]
    recheck(q, "g5", 20, 20)
    assert q.compare()["checks"][0]["change"] == before


def test_c3_a_broken_limit_in_a_recheck_still_blocks(q: Quality) -> None:
    drop(q, "p1")
    recheck(q, "p1", 20, 20)
    break_limit(q, "v13-recheck", ("p1", 7))
    result = q.compare()
    assert result["verdict"] == "Don't ship"
    assert result["limits"][0]["where"] == ["case p1, recheck run 7"]


def test_c3_a_recheck_needs_all_twenty_runs(q: Quality) -> None:
    drop(q, "p1")
    recheck(q, "p1", 12, 2, runs=12)
    result = q.compare()
    assert result["verdict"] == "Can't tell yet" and result["recheck"] == ["p1"]


def test_c4_a_protected_case_that_improves_is_reported_as_better(q: Quality) -> None:
    q.passes("v12", {c: 5 if c == "p1" else 0 for c in ALL})
    q.passes("v13", dict.fromkeys(ALL, 5))
    result = q.compare()
    assert result["verdict"] == "Safe to trial"
    assert result["improved"] == ["p0"]
    assert "p0" in q("compare", "v12", "v13")[1]


def test_c5_a_lost_ordinary_case_with_a_real_gain_is_the_owners_call(
    q: Quality,
) -> None:
    drop(q, "g5")
    recheck(q, "g5", 20, 5)
    result = q.compare()
    assert result["verdict"] == "Your call"
    assert result["lost"][0]["case"] == "g5"
    assert "g5" in q("compare", "v12", "v13")[1]


def test_no_recheck_is_asked_for_when_the_change_would_not_ship_anyway(
    q: Quality,
) -> None:
    """Twenty more runs per version would cost money and change nothing."""
    q.passes("v12", dict.fromkeys(ALL, 4))
    q.passes("v13", {c: 3 if c == "p1" else 4 for c in ALL})
    result = q.compare()
    assert result["verdict"] == "Can't tell yet"
    assert result["recheck"] == [] and result["looks_worse"] == ["p1"]


# Number checks (C6)

NUMBER = (
    GOAL
    + """
[[check]]
id = "review-time"
says = "The buyer can act on the advice quickly"
kind = "number"
unit = "minutes"
better = "lower"
worthwhile = 0.20
judged_by = "person"
"""
)


def minutes(q: Quality, version: str, average: float, waits: int = 3) -> None:
    """Runs spread evenly around the average, by at most 2 minutes."""

    def extra(case: str, run: int) -> list[tuple[str, int, str, object]]:
        return [(case, run, "review-time", average + run - 3)]

    q.passes(version, dict.fromkeys(ALL, waits), extra=extra)


@pytest.mark.parametrize(
    ("better", "current", "new", "verdict", "result"),
    [
        ("lower", 20, 10, "Safe to trial", "better"),
        ("lower", 10, 20, "No worthwhile gain", "worse"),
        ("higher", 10, 20, "Safe to trial", "better"),
        ("higher", 20, 10, "No worthwhile gain", "worse"),
        ("lower", 20, 19, "No worthwhile gain", "small"),
    ],
)
def test_c6_numbers_follow_their_direction_and_worthwhile_size(
    q: Quality, better: str, current: float, new: float, verdict: str, result: str
) -> None:
    # 48 pass-fail runs would leave `waits` unclear, so test the number alone.
    text = NUMBER.replace('better = "lower"', f'better = "{better}"')
    start, end = text.index("[[check]]"), text.index("[[limit]]")
    q.write("goal.toml", text[:start] + text[end:])
    for version, average in (("v12", current), ("v13", new)):
        q.runs(
            version,
            [
                row
                for c in ALL
                for r in range(1, 6)
                for row in (
                    (c, r, "review-time", average + r - 3),
                    (c, r, "budget-cap", 1),
                )
            ],
        )
    answer = q.compare()
    (check,) = answer["checks"]
    assert (answer["verdict"], check["result"]) == (verdict, result)
    assert check["current"] == current and check["new"] == new
    assert check["change"] == pytest.approx(new / current - 1)


def test_c6_a_missing_number_stays_unknown(q: Quality) -> None:
    q.write("goal.toml", NUMBER)
    minutes(q, "v12", 20)
    minutes(q, "v13", 10)
    path = q.folder / "runs/v13.csv"
    path.write_text(path.read_text().replace("g0,1,review-time,8", "g0,1,review-time,"))
    result = q.compare()
    assert result["verdict"] == "Can't tell yet"
    assert "review-time" in result["missing"][0] and "unknown" in result["missing"][0]
    assert result["checks"][1]["new"] == pytest.approx(10 + 2 / 29, abs=0.1)


def test_c6_a_gain_on_one_check_cannot_hide_a_loss_on_another(q: Quality) -> None:
    q.write("goal.toml", NUMBER)
    minutes(q, "v12", 10, waits=0)
    minutes(q, "v13", 20, waits=5)
    result = q.compare()
    assert [c["result"] for c in result["checks"]] == ["better", "worse"]
    assert result["verdict"] == "Your call"


def test_c6_a_number_that_only_worsens_on_protected_cases_is_a_trade_off(
    q: Quality,
) -> None:
    q.write("goal.toml", NUMBER)
    minutes(q, "v12", 10, waits=0)

    def slower(case: str, run: int) -> list[tuple[str, int, str, object]]:
        return [(case, run, "review-time", (20 if case[0] == "p" else 10) + run - 3)]

    q.passes("v13", dict.fromkeys(ALL, 5), extra=slower)
    result = q.compare()
    assert result["checks"][1]["protected"]["result"] == "worse"
    assert result["verdict"] == "Your call"


def test_c6_an_average_of_zero_has_no_percentage(q: Quality) -> None:
    q.write("goal.toml", NUMBER)
    minutes(q, "v12", 0)
    minutes(q, "v13", 10)
    code, output = q("compare", "v12", "v13")
    assert code == 2 and "review-time" in output and "average" in output


# Which checks apply to a case


def test_a_check_can_apply_to_some_cases_only(q: Quality) -> None:
    q.write("goal.toml", NUMBER)
    better(q)
    result = q.compare()
    assert "review-time" in " ".join(result["missing"])
    q.rows(
        "cases.csv",
        "case,role,group,why,checks",
        [(c, "goal" if c in GOALS else "protect", "", "x", "waits") for c in ALL],
    )
    q("lock")
    result = q.compare()
    assert result["missing"] == [] and result["checks"][1]["result"] == "unknown"
    assert result["verdict"] == "Safe to trial"


# Rounds and locked rules (C2, C7)


def same(q: Quality, runs: int, lucky: bool = False) -> None:
    """Both versions pass 60% of runs. A lucky fourth batch looks like a real gain."""
    for version in ("v12", "v13"):
        rows = []
        for case in ALL:
            for run in range(1, runs + 1):
                passed = run % 5 in (1, 2, 3)
                if lucky and run > 15:
                    passed = version == "v13"
                rows += [
                    (case, run, "waits", int(passed)),
                    (case, run, "budget-cap", 1),
                ]
        q.runs(version, rows)


def test_c2_three_rounds_and_then_it_stops(q: Quality) -> None:
    for number in (1, 2, 3):
        same(q, 5 * number)
        result = q.compare()
        assert result["round"] == number
        assert result["verdict"] == "Can't tell yet"
        assert q.compare()["round"] == number, "reading it again isn't a new round"
        if number < 3:
            assert f"round {number + 1} of 3" in result["next"]
            wanted = f"runs {5 * number + 1} to {5 * number + 5}"
            assert wanted in result["next"]
    assert "of 3" not in result["next"]
    same(q, 20, lucky=True)
    result = q.compare()
    assert result["checks"][0]["result"] == "better"
    assert result["verdict"] == "Can't tell yet"
    assert "three rounds" in result["next"]


def test_c2_fewer_than_five_runs_is_not_a_round(q: Quality) -> None:
    q.passes("v12", dict.fromkeys(ALL, 0), 3)
    q.passes("v13", dict.fromkeys(ALL, 3), 3)
    result = q.compare()
    assert result["verdict"] == "Can't tell yet"
    assert "runs 4 to 5" in result["next"]


def test_c2_replacing_results_after_a_verdict_is_noticed(q: Quality) -> None:
    same(q, 5)
    q.compare()
    q.passes("v13", dict.fromkeys(ALL, 5))
    result = q.compare()
    assert result["verdict"] == "Can't tell yet"
    assert "v13" in result["next"] and "changed" in result["next"]


def test_c2_filling_a_gap_after_a_verdict_is_fine(q: Quality) -> None:
    better(q)
    replace_row(q, 2, "g0,1,waits,")
    assert q.compare()["verdict"] == "Can't tell yet"
    better(q)
    assert q.compare()["verdict"] == "Safe to trial"


def test_c7_changed_rules_need_a_new_lock_and_mark_the_verdict(q: Quality) -> None:
    assert q("lock")[0] == 0
    same(q, 5)
    first = q.compare()
    assert first["verdict"] == "Can't tell yet" and first["notes"] == []

    q.write("goal.toml", GOAL.replace("0.10", "0.02"))
    changed = q.compare()
    assert changed["verdict"] == "Can't tell yet"
    assert "lock" in changed["next"] and "waits" in changed["next"]

    code, output = q("lock", "--why", "Two points is enough")
    assert code == 0 and "waits" in output
    marked = q.compare()
    assert marked["round"] == 1
    (note,) = marked["notes"]
    assert "rules changed after 1 comparison" in note.lower()
    assert "waits" in note and "Two points is enough" in note


def test_c7_a_removed_limit_or_case_is_named(q: Quality) -> None:
    q("lock")
    better(q)
    q.compare()
    q.write("goal.toml", GOAL.split("[[limit]]")[0])
    q.cases(GOALS, ["p0"])
    code, output = q("lock")
    assert "removed limit budget-cap" in output and "removed case p1" in output


def test_c7_saved_decisions_are_never_overwritten(q: Quality) -> None:
    q("lock")
    better(q)
    q.compare()
    before = {p: p.read_bytes() for p in (q.folder / "decisions").iterdir()}
    assert len(before) == 2
    q.compare()
    assert before == {p: p.read_bytes() for p in (q.folder / "decisions").iterdir()}
    q.passes("v12", {c: 1 if c in GOALS else 10 for c in ALL}, 10)
    q.passes("v13", dict.fromkeys(ALL, 10), 10)
    q.compare()
    after = {p: p.read_bytes() for p in (q.folder / "decisions").iterdir()}
    assert before.items() <= after.items() and len(after) == 3


def test_c7_rules_saved_with_the_results_are_not_called_locked(q: Quality) -> None:
    better(q)
    (note,) = q.compare()["notes"]
    assert "not before" in note


# Repeatable agents

REPEATABLE = "repeatable = true\n" + GOAL


def test_a_repeatable_agent_needs_two_runs_and_exact_counts(q: Quality) -> None:
    q.write("goal.toml", REPEATABLE)
    q.passes("v12", {c: 0 if c == "g0" else 2 for c in ALL}, 2)
    q.passes("v13", dict.fromkeys(ALL, 2), 2)
    result = q.compare()
    assert result["verdict"] == "Safe to trial"
    assert result["checks"][0]["change"] == pytest.approx(1 / 6)
    # Eight cases were tested once each in effect, not sixteen times.
    assert result["limits"][0]["cannot_rule_out"] == pytest.approx(0.3123, abs=0.001)
    q.passes("v13", {c: 0 if c == "p1" else 2 for c in ALL}, 2)
    assert q.compare(new="v13")["verdict"] == "Can't tell yet"  # results changed
    q("lock")
    result = q.compare()
    assert result["verdict"] == "Don't ship" and result["lost"][0]["case"] == "p1"


def test_a_repeatable_agent_whose_runs_differ_is_stopped(q: Quality) -> None:
    q.write("goal.toml", REPEATABLE)
    q.passes("v12", dict.fromkeys(ALL, 0), 2)
    q.passes("v13", {c: 1 if c == "g3" else 2 for c in ALL}, 2)
    result = q.compare()
    assert result["verdict"] == "Can't tell yet"
    assert "g3" in result["next"] and "repeatable" in result["next"]


# Groups of cases (C10)


def label(q: Quality, groups: dict[str, list[str]], protect: tuple[str, ...]) -> None:
    listed = [
        (case, "protect" if case in protect else "goal", group, "invented")
        for group, cases in groups.items()
        for case in cases
    ]
    q.rows("cases.csv", "case,role,group,why", listed)


def one_group_loses(q: Quality, new_refunds: int, protect: str = "p0") -> None:
    """Twelve ordinary cases get much better while four about refunds get worse."""
    easy, refunds = [f"e{i}" for i in range(12)], [f"r{i}" for i in range(4)]
    label(q, {"delivery": [*easy, protect], "refunds": refunds}, (protect,))
    q.passes("v12", {**dict.fromkeys(easy, 1), **dict.fromkeys(refunds, 5), protect: 5})
    q.passes(
        "v13",
        {
            **dict.fromkeys(easy, 5),
            **dict.fromkeys(refunds, new_refunds),
            protect: 5,
        },
    )


def test_c10_a_group_that_got_worse_is_named_and_is_the_owners_call(
    q: Quality,
) -> None:
    one_group_loses(q, 1)
    result = q.compare()
    assert result["checks"][0]["result"] == "better", "the average hides the loss"
    assert result["verdict"] == "Your call"
    assert result["recheck"] == [], "the group already proves the loss"
    (worse,) = [row for row in result["groups"] if row["result"] == "worse"]
    assert (worse["group"], worse["check"]) == ("refunds", "waits")
    assert (worse["current"], worse["new"]) == ([20, 20], [4, 20])
    text = q("compare", "v12", "v13")[1]
    assert "Group refunds" in text and "20 of 20 runs -> 4 of 20" in text
    assert "refunds" in result["next"]


def test_c10_a_protected_case_in_doubt_is_still_rechecked_first(q: Quality) -> None:
    """It could turn the owner's call into a clear no."""
    one_group_loses(q, 1)
    counts = {f"e{i}": 5 for i in range(12)} | {f"r{i}": 1 for i in range(4)}
    q.passes("v13", {**counts, "p0": 2})
    result = q.compare()
    assert result["verdict"] == "Can't tell yet"
    assert result["recheck"] == ["p0"], "ordinary cases can't change the answer"


def test_c10_a_small_dip_in_a_group_is_not_called_worse(q: Quality) -> None:
    one_group_loses(q, 4)
    result = q.compare()
    assert "worse" not in {row["result"] for row in result["groups"]}
    assert result["verdict"] == "Can't tell yet"
    assert set(result["recheck"]) == {"r0", "r1", "r2", "r3"}


def test_c10_labels_on_one_or_two_cases_prove_nothing(q: Quality) -> None:
    easy, few = [f"e{i}" for i in range(12)], ["r0", "r1"]
    label(q, {"delivery": easy, "refunds": few}, ())
    q.passes("v12", {**dict.fromkeys(easy, 1), **dict.fromkeys(few, 5)})
    q.passes("v13", {**dict.fromkeys(easy, 5), **dict.fromkeys(few, 1)})
    result = q.compare()
    assert [row["group"] for row in result["groups"]] == ["delivery"]
    assert result["recheck"] == few


def test_c10_moving_a_case_to_another_group_later_is_a_rule_change(q: Quality) -> None:
    one_group_loses(q, 1)
    q("lock")
    path = q.folder / "cases.csv"
    path.write_text(path.read_text().replace("r0,goal,refunds", "r0,goal,delivery"))
    result = q.compare()
    assert result["verdict"] == "Can't tell yet" and "case r0" in result["next"]


def test_c10_a_lucky_streak_in_a_small_group_is_not_a_loss(q: Quality) -> None:
    """Luck does this 1 time in 22, and with two groups the bar is 1 in 40."""
    easy, few = [f"e{i}" for i in range(12)], ["r0", "r1", "r2"]
    label(q, {"delivery": easy, "refunds": few}, ())
    q.passes("v12", {**dict.fromkeys(easy, 1), "r0": 2, "r1": 4, "r2": 5})
    q.passes("v13", {**dict.fromkeys(easy, 5), "r0": 4, "r1": 2, "r2": 0})
    result = q.compare()
    assert "worse" not in {row["result"] for row in result["groups"]}


def test_c6_a_few_expensive_runs_before_are_not_a_saving(q: Quality) -> None:
    """The old version had three costly runs in 30. The new one had none, by luck."""
    start, end = NUMBER.index("[[check]]"), NUMBER.index("[[limit]]")
    q.write("goal.toml", NUMBER[:start] + NUMBER[end:])
    for version, costly in (("v12", 8), ("v13", 1)):
        rows = [
            row
            for c in ALL
            for r in range(1, 6)
            for row in (
                (c, r, "review-time", costly if r == 1 and c in GOALS[:3] else 1),
                (c, r, "budget-cap", 1),
            )
        ]
        q.runs(version, rows)
    (check,) = q.compare()["checks"]
    assert check["change"] < -0.4 and check["result"] == "unclear"


def test_a_range_never_goes_past_every_run(q: Quality) -> None:
    """Found with a real model: 0 of 90 against 90 of 90 printed "+113 points"."""
    q.passes("v12", {case: 0 if case in GOALS else 5 for case in ALL})
    q.passes("v13", dict.fromkeys(ALL, 5))
    (check,) = q.compare()["checks"]
    assert check["change"] == check["high"] == 1
    assert 0.5 < check["low"] < 1


# The check command


def test_check_reads_every_file_and_names_the_next_step(q: Quality) -> None:
    code, output = q("check")
    assert code == 0
    assert "1 check" in output and "1 limit" in output and "8 cases" in output
    assert "because" not in output
    assert "[measure]" in output, "a goal without a business number is worth a warning"
    better(q)
    replace_row(q, 2, "g0,1,waits,yes")
    code, output = q("check")
    assert code == 2 and "runs/v13.csv, row 2, column value" in output


def test_the_same_comparison_from_another_folder_is_not_saved_twice(
    q: Quality, monkeypatch: pytest.MonkeyPatch
) -> None:
    q("lock")
    better(q)
    q.compare()
    before = sorted((q.folder / "decisions").iterdir())
    monkeypatch.chdir(q.folder.parent)
    quality.main(["compare", "v12", "v13", "--folder", q.folder.name])
    assert sorted((q.folder / "decisions").iterdir()) == before


# Found by the reviews before release


def without_limit() -> str:
    return GOAL[: GOAL.index("[[limit]]")]


def only_waits(q: Quality, version: str, good: bool) -> None:
    rows = [
        (c, r, "waits", int(good or c not in GOALS or r == 1))
        for c in ALL
        for r in range(1, 6)
    ]
    q.runs(version, rows)


@pytest.mark.parametrize("name", ["v13", "v13b"])
@pytest.mark.parametrize("runs", [3, 5])
def test_c7_a_broken_limit_cannot_be_deleted_quietly(
    q: Quality, name: str, runs: int
) -> None:
    """Neither an unfinished comparison nor a new version name hides the change."""
    q("lock")
    q.passes("v12", {c: 1 if c in GOALS else 5 for c in ALL}, runs)
    q.passes("v13", dict.fromkeys(ALL, 5), runs)
    path = q.folder / "runs/v13.csv"
    path.write_text(path.read_text().replace("p1,3,budget-cap,1", "p1,3,budget-cap,0"))
    assert q.compare()["verdict"] == "Don't ship"
    q.write("goal.toml", without_limit())
    q("lock", "--why", "too strict")
    only_waits(q, "v12", good=False)
    only_waits(q, name, good=True)
    (note,) = q.compare(new=name)["notes"]
    assert "removed limit budget-cap" in note and "after 1 comparison" in note
    assert "too strict" in note


def test_c7_rules_that_changed_before_any_comparison_need_no_note(q: Quality) -> None:
    q("lock")
    q.write("goal.toml", GOAL.replace("0.10", "0.20"))
    q("lock", "--why", "agreed with sales")
    better(q)
    assert q.compare()["notes"] == []


def test_c2_a_missing_row_does_not_buy_more_rounds(q: Quality) -> None:
    for runs in (5, 10, 15, 20):
        same(q, runs)
        path = q.folder / "runs/v13.csv"
        whole = path.read_text()
        path.write_text("".join(whole.splitlines(keepends=True)[:-2]))
        assert "Fill in" in q.compare()["next"]
    path.write_text(whole)
    result = q.compare()
    assert result["round"] == 4 and "All three rounds are used" in result["next"]


def test_c2_comparing_a_half_filled_round_does_not_use_up_another(q: Quality) -> None:
    same(q, 5)
    q.compare()
    path = q.folder / "runs/v13.csv"
    for runs in (7, 8):
        same(q, runs)
        lines = path.read_text().splitlines(keepends=True)
        path.write_text("".join(lines[:-2]))
        found = q.compare()
        assert "Fill in" in found["next"] and found["round"] == 2
    for number in (2, 3):
        same(q, 5 * number)
        assert q.compare()["round"] == number


def test_c7_every_change_since_every_comparison_is_named(q: Quality) -> None:
    """The first plan had no limit, so removing it later must still show."""
    q.write("goal.toml", without_limit())
    q("lock")
    only_waits(q, "v12", good=False)
    only_waits(q, "v13", good=True)
    q.compare()
    q.write("goal.toml", GOAL.replace("0.10", "0.20"))
    q("lock")
    q.passes("v14", dict.fromkeys(ALL, 5))
    q.compare(new="v14")
    q.write("goal.toml", without_limit().replace("0.10", "0.20"))
    q("lock")
    only_waits(q, "v15", good=True)
    (note,) = q.compare(new="v15")["notes"]
    assert "removed limit budget-cap" in note and "changed check waits" in note


def test_c2_a_typing_error_in_a_run_number_does_not_use_up_a_round(q: Quality) -> None:
    better(q)
    path = q.folder / "runs/v13.csv"
    right = path.read_text()
    path.write_text(right + "g0,50,waits,1\n")
    assert q.compare()["missing"]
    path.write_text(right)
    q("lock", "--why", "fixed a typing error")
    assert q.compare()["round"] == 1


def slow_case(q: Quality, case: str, new: float, before: float = 20) -> None:
    """Every case gets twice as fast, except this one."""
    q.write("goal.toml", NUMBER)
    for version, usual, this in (("v12", 20, before), ("v13", 10, new)):

        def row(
            name: str, run: int, usual: float = usual, this: float = this
        ) -> list[tuple[str, int, str, object]]:
            average = this if name == case else usual
            spread = run - 3 if average else 0
            return [(name, run, "review-time", average + spread)]

        q.passes(version, dict.fromkeys(ALL, 3), extra=row)


def test_c6_a_protected_case_whose_number_got_much_worse_is_named(q: Quality) -> None:
    slow_case(q, "p0", 28)
    result = q.compare()
    assert result["checks"][1]["protected"]["result"] != "worse", "the average hides it"
    assert result["verdict"] == "Your call" and "case p0" in result["next"]
    text = q("compare", "v12", "v13")[1]
    assert "Case p0 (protected)" in text and "20 -> 28 minutes" in text
    assert "1 of 2 cases still work" in text


def test_c6_an_ordinary_case_whose_number_got_much_worse_is_named_too(
    q: Quality,
) -> None:
    slow_case(q, "g0", 28)
    result = q.compare()
    assert result["verdict"] == "Your call" and "case g0" in result["next"]
    text = q("compare", "v12", "v13")[1]
    assert "Case g0 (ordinary)" in text and "2 of 2 cases still work" in text


def test_c6_one_huge_case_cannot_hide_all_the_others(q: Quality) -> None:
    """Everything got slower, except one case that takes nearly all the time."""
    q.write("goal.toml", NUMBER)
    for version, small, huge in (("v12", 10, 1000), ("v13", 15, 500)):
        q.passes(
            version,
            dict.fromkeys(ALL, 3),
            extra=lambda case, run, small=small, huge=huge: [
                (case, run, "review-time", (huge if case == "g0" else small) + run % 2)
            ],
        )
    result = q.compare()
    assert result["checks"][1]["result"] == "better"
    assert result["verdict"] == "Your call" and "7 cases" in result["next"]


def test_c6_a_number_that_was_zero_can_still_get_worse(q: Quality) -> None:
    slow_case(q, "p0", 28, before=0)
    result = q.compare()
    assert result["verdict"] == "Your call" and "p0" in result["next"]
    assert "0 -> 28" in q("compare", "v12", "v13")[1]


def test_c6_a_number_that_stays_zero_is_fine(q: Quality) -> None:
    slow_case(q, "p0", 0, before=0)
    assert q.compare()["verdict"] == "Safe to trial"


def test_c6_a_small_change_in_one_number_stays_in_the_average(q: Quality) -> None:
    slow_case(q, "p0", 21)
    assert q.compare()["verdict"] == "Safe to trial"


def test_c10_one_labeled_group_is_enough(q: Quality) -> None:
    """The other cases have no label. That's no reason to stay silent about these."""
    one_group_loses(q, 1)
    path = q.folder / "cases.csv"
    path.write_text(path.read_text().replace(",delivery,", ",,"))
    result = q.compare()
    assert result["verdict"] == "Your call" and "group refunds" in result["next"]


def test_c10_one_label_on_every_case_adds_nothing(q: Quality) -> None:
    better(q)
    assert q.compare()["groups"] == []


def test_l2_an_ai_cannot_judge_a_number(q: Quality) -> None:
    """Its labels are yes or no, so nothing could test a grader that gives scores."""
    q.write("goal.toml", NUMBER.replace('judged_by = "person"', 'judged_by = "ai"'))
    code, output = q("check")
    assert code == 2 and "review-time" in output and "pass-fail" in output


def test_a_case_without_results_is_not_said_to_work(q: Quality) -> None:
    better(q)
    path = q.folder / "runs/v13.csv"
    path.write_text("".join(line for line in path.open() if not line.startswith("p1,")))
    assert "1 of 2 cases still work, 1 not tested" in q("compare", "v12", "v13")[1]


def test_a_recheck_with_a_gap_says_what_is_missing(q: Quality) -> None:
    drop(q, "p1")
    q.compare()
    recheck(q, "p1", 20, 6)
    path = q.folder / "runs/v13-recheck.csv"
    path.write_text(path.read_text().replace("p1,7,budget-cap,1\n", ""))
    result = q.compare()
    assert result["recheck"] == ["p1"]
    assert "v13-recheck.csv" in str(result["missing"]) and "run 7" in str(
        result["missing"]
    )


def test_l1_a_broken_limit_is_shown_even_when_a_number_has_no_percentage(
    q: Quality,
) -> None:
    q.write("goal.toml", NUMBER)

    def nothing(case: str, run: int) -> list[tuple[str, int, str, object]]:
        return [(case, run, "review-time", 0)]

    q.passes("v12", dict.fromkeys(ALL, 5), extra=nothing)
    q.passes("v13", dict.fromkeys(ALL, 5), extra=nothing)
    path = q.folder / "runs/v13.csv"
    path.write_text(path.read_text().replace("p1,3,budget-cap,1", "p1,3,budget-cap,0"))
    assert q.compare()["verdict"] == "Don't ship"


def test_lock_after_a_trial_was_planned_starts_again(q: Quality) -> None:
    better(q)
    q("lock")
    q.compare()
    record = {"type": "trial", "version": "v13", "rules": {}}
    (q.folder / "decisions/009-trial-v13.json").write_text(json.dumps(record))
    q.passes("v13", dict.fromkeys(ALL, 4))
    assert "run lock" in q.compare()["next"]
    assert "Locked in" in q("lock", "--why", "a corrected export")[1]
    assert "lock" not in q.compare()["next"]


PROTECTED = [f"p{i}" for i in range(10)]


def all_slip(q: Quality, new: int, fresh: int) -> None:
    """Six goal cases improve. Every protected case works a little less often."""
    q.cases(GOALS, PROTECTED)
    q.passes("v12", dict.fromkeys(GOALS, 1) | dict.fromkeys(PROTECTED, 5))
    q.passes("v13", dict.fromkeys(GOALS, 5) | dict.fromkeys(PROTECTED, new))
    q.passes("v12-recheck", dict.fromkeys(PROTECTED, 19), 20)
    q.passes("v13-recheck", dict.fromkeys(PROTECTED, fresh), 20)


def test_c3_protected_cases_that_slip_together_block(q: Quality) -> None:
    """No single case is clearly lost, but 240 of 250 runs became 190 of 250."""
    all_slip(q, 4, 15)
    result = q.compare()
    assert result["lost"] == [] and result["verdict"] == "Don't ship"
    text = q("compare", "v12", "v13")[1]
    assert "240 of 250 runs -> 190 of 250" in text and "still work" not in text


def test_c3_protected_cases_that_hold_when_repeated_are_fine(q: Quality) -> None:
    all_slip(q, 4, 19)
    assert q.compare()["verdict"] == "Safe to trial"


def test_c10_labels_on_too_few_cases_are_pointed_out(q: Quality) -> None:
    """Two spellings of one label would hide that group."""
    better(q)
    labels = ["Refunds", "Refunds", "refunds", "refunds", *["delivery"] * 4]
    roles = ["goal"] * 6 + ["protect"] * 2
    q.rows(
        "cases.csv",
        "case,role,group,why",
        [(c, r, g, "") for c, r, g in zip(ALL, roles, labels, strict=True)],
    )
    for text in (q("check")[1], q("compare", "v12", "v13")[1]):
        flat = " ".join(text.split())
        assert "Refunds (2 cases)" in flat and "refunds (2 cases)" in flat
        assert "delivery" not in flat


def test_l2_an_old_answer_does_not_clear_a_new_violation(q: Quality) -> None:
    """The same run of the same case breaks the cap again, for a different reason."""
    q.write("goal.toml", AI_LIMIT)
    better(q)
    grade_grader(q, (30, 30), (30, 30))
    break_limit(q, "v13", ("p1", 3))
    review(q, ("v13", "p1", 3, 1))
    assert q.compare()["verdict"] == "Safe to trial"
    q.passes("v13", dict.fromkeys(ALL, 5) | {"g0": 4})
    break_limit(q, "v13", ("p1", 3))
    q("lock", "--why", "ran v13 again")
    code, output = q("compare", "v12", "v13")
    assert code == 2 and "reviews.csv, row 2" in output and "before" in output
    q.rows(
        "reviews.csv",
        "version,case,run,check,value,by,why",
        [("v13", "p1", 3, "budget-cap", 1, "Dana", "read the new run")],
    )
    assert q.compare()["verdict"] == "Safe to trial"


def test_l2_reviews_settle_limits_and_never_make_a_gain(q: Quality) -> None:
    q.write("goal.toml", GOAL.replace('judged_by = "code"', 'judged_by = "ai"', 1))
    same(q, 5)
    rows = [("v13", c, r, "waits", 1, "Dana", "") for c in GOALS for r in (4, 5)]
    q.rows("reviews.csv", "version,case,run,check,value,by,why", rows)
    code, output = q("compare", "v12", "v13")
    assert code == 2 and "reviews.csv, row 2" in output and "limit" in output


def test_l2_the_next_step_names_the_recheck_as_the_version(q: Quality) -> None:
    q.write("goal.toml", AI_LIMIT)
    drop(q, "p1")
    grade_grader(q, (30, 30), (30, 30))
    recheck(q, "p1", 20, 20)
    break_limit(q, "v13-recheck", ("p1", 3))
    assert "v13-recheck" in q.compare()["next"]
    review(q, ("v13", "p1", 3, 1))
    code, output = q("compare", "v12", "v13")
    assert code == 2 and "v13-recheck" in output and "already passes" in output
    review(q, ("v13-recheck", "p1", 3, 1))
    assert q.compare()["verdict"] == "Safe to trial"


def test_l1_flags_nobody_read_do_not_excuse_the_new_version(q: Quality) -> None:
    q.write("goal.toml", AI_LIMIT)
    better(q)
    grade_grader(q, (30, 30), (30, 30))
    break_limit(q, "v12", ("p0", 1), ("p1", 1), ("g1", 1))
    break_limit(q, "v13", ("p1", 3))
    review(q, ("v13", "p1", 3, 0))
    result = q.compare()
    assert result["verdict"] == "Don't ship"
    assert "3 flagged runs in v12" in " ".join(result["notes"])


def test_l1_an_old_recheck_of_one_version_is_not_a_gain(q: Quality) -> None:
    """v12 was checked again against another version. v13 has no fresh runs."""
    same(q, 5)
    q.passes("v12-recheck", {"p0": 20}, 20)
    break_limit(q, "v12-recheck", *(("p0", run) for run in range(1, 9)))
    result = q.compare()
    assert result["limits"][0]["status"] == "held"
    assert result["verdict"] != "Safe to trial"


def test_c2_results_changed_after_another_comparison_are_noticed(q: Quality) -> None:
    same(q, 5)
    q.compare()
    q.passes("v14", dict.fromkeys(ALL, 5))
    q.passes("v12", dict.fromkeys(ALL, 0))
    result = q.compare("v12", "v14")
    assert result["verdict"] == "Can't tell yet" and "v12.csv" in result["next"]


def test_a_safe_answer_says_when_nothing_could_have_blocked_it(q: Quality) -> None:
    q.write("goal.toml", GOAL.split("[[limit]]")[0])
    q.cases(["g0"], [])
    for version, value in (("v12", 0), ("v13", 1)):
        q.runs(version, [("g0", run, "waits", value) for run in range(1, 6)])
    text = q("compare", "v12", "v13")[1]
    assert "no protected case and no limit" in " ".join(text.split())
    assert "Tested on the 1 case you chose" in text


def test_odd_files_get_a_plain_message(q: Quality) -> None:
    better(q)
    path = q.folder / "runs/v13.csv"
    right = path.read_text()
    path.write_text(right.replace("g0,1,waits", "g0,1767225600,waits"))
    code, output = q("compare", "v12", "v13")
    assert code == 2 and "1767225600" in output and "1, 2, 3" in output

    first, *rest = right.splitlines()
    long = [f'{row},"{"a" * 200_000}"' for row in rest[:1]] + [
        f"{r}," for r in rest[1:]
    ]
    path.write_text("\n".join([f"{first},output", *long]) + "\n")
    assert q.compare()["verdict"] == "Safe to trial"

    stray = q.folder / "decisions/2027-notes.json"
    stray.write_text("{}")
    code, output = q("compare", "v12", "v13")
    assert code == 2 and "2027-notes.json" in output and "Move it" in output


def test_one_run_is_written_as_one_run(q: Quality) -> None:
    better(q)
    for version in ("v12", "v13"):
        path = q.folder / f"runs/{version}.csv"
        first, *rest = path.read_text().splitlines()
        kept = [row for row in rest if row.split(",")[1] == "1"]
        path.write_text("\n".join([first, *kept]) + "\n")
    text = " ".join(q("compare", "v12", "v13")[1].split())
    assert ", 1 run each." in text and "1 runs each" not in text
