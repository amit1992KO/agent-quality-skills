"""Files in, verdict and exit code out. The criteria are C1 to C10 and L1 to L3."""

import subprocess
import sys

import pytest
import quality

from tests.conftest import GOAL, ROOT, Quality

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


def test_c3_the_recheck_bar_rises_with_the_number_of_cases(q: Quality) -> None:
    """Exact odds of a false alarm, worked out here without the tool's code."""
    from math import comb

    def alarm(bar: int) -> float:
        odds = [comb(20, i) * 0.8**i * 0.2 ** (20 - i) for i in range(21)]
        return sum(odds[i] * odds[j] for i in range(21) for j in range(i - bar + 1))

    for pairs, bar in ((6, 6), (18, 7), (63, 8), (248, 9)):
        # A stable case looks worse at least once in three rounds 55% of the time.
        assert 0.55 * pairs * alarm(bar) <= 0.05 < 0.55 * (pairs + 1) * alarm(bar)
    # This suite has 8 pairs, so 6 fewer passes isn't enough but 7 is.
    drop(q, "p1")
    recheck(q, "p1", 20, 14)
    assert q.compare()["verdict"] == "Safe to trial"
    q("lock")  # results that were already compared can't change without this
    recheck(q, "p1", 20, 13)
    assert q.compare()["verdict"] == "Don't ship"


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
    assert result["groups"] == [], "one group is left, and it is no comparison"
    assert result["recheck"] == few


def test_c10_moving_a_case_to_another_group_later_is_a_rule_change(q: Quality) -> None:
    one_group_loses(q, 1)
    q("lock")
    path = q.folder / "cases.csv"
    path.write_text(path.read_text().replace("r0,goal,refunds", "r0,goal,delivery"))
    result = q.compare()
    assert result["verdict"] == "Can't tell yet" and "case r0" in result["next"]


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
