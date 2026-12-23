"""Step 4 through the command line: plan a trial, then read its answer. R2 to R6."""

import csv
import json
import random
import re
from collections.abc import Callable, Mapping
from datetime import date, timedelta
from typing import Any

import pytest

from tests.conftest import GOAL, Quality

pytestmark = pytest.mark.unit

MEASURE = """
[measure]
name = "cost per qualified lead"
top = "spend"
bottom = "leads"
better = "lower"
worthwhile = 0.10
settles_after_days = 30

[[watch]]
name = "qualified leads"
column = "leads"
allowed_drop = 0.05
"""
TRIAL = """
version = "v13"
start = 2027-01-11
end = 2027-02-07
split = "random"
units = "campaigns"
"""
START, END = date(2027, 1, 11), date(2027, 2, 7)
PLANNED, SETTLED = "2027-01-04", "2027-03-09"
UNITS = {f"c{i:02d}": "easy" if i % 3 else "hard" for i in range(24)}
Values = Callable[[str, date], Mapping[str, object]]


class Trial:
    """An invented business: 24 campaigns with a row per week."""

    def __init__(self, q: Quality, noise: float = 0.02) -> None:
        self.q, self.noise = q, noise
        self.rows: list[dict[str, object]] = []
        q.write("goal.toml", GOAL + MEASURE)
        q.write("trial.toml", TRIAL)
        self.add(START - timedelta(weeks=8), START)

    def add(self, first: date, stop: date, change: Values | None = None) -> None:
        rng = random.Random(first.toordinal())
        for week in range((stop - first).days // 7):
            day = first + timedelta(days=7 * week + 6)
            for unit, segment in UNITS.items():
                price = 60 if segment == "easy" else 140
                row: dict[str, object] = {
                    "date": day,
                    "unit": unit,
                    "segment": segment,
                    "spend": round(20 * price * rng.lognormvariate(0, self.noise), 2),
                    "leads": 20,
                }
                self.rows.append(row | dict(change(unit, day) if change else {}))
        self.save()

    def save(self) -> None:
        columns = list(dict.fromkeys(key for row in self.rows for key in row))
        self.q.rows(
            "business.csv",
            ",".join(columns),
            [[row.get(key, "") for key in columns] for row in self.rows],
        )

    def groups(self) -> dict[str, str]:
        with (self.q.folder / "groups.csv").open() as stream:
            return {row["unit"]: row["group"] for row in csv.DictReader(stream)}

    def plan(self, today: str = PLANNED) -> tuple[int, str]:
        return self.q("plan-trial", "--today", today)

    def run(
        self,
        effect: float = 1.0,
        season: float = 1.0,
        extra: Values | None = None,
        stop: date = END + timedelta(days=1),
    ) -> None:
        """Four trial weeks. `effect` applies only where the agent worked."""
        groups = self.groups()
        rng = random.Random(7)

        def values(unit: str, day: date) -> Mapping[str, object]:
            price = 60 if UNITS[unit] == "easy" else 140
            price *= season * (effect if groups.get(unit) == "agent" else 1)
            spend = round(20 * price * rng.lognormvariate(0, self.noise), 2)
            return {"spend": spend} | dict(extra(unit, day) if extra else {})

        self.add(START, stop, values)

    def result(self, today: str = SETTLED) -> dict[str, Any]:
        code, text = self.q("result", "--today", today, "--json")
        assert text.startswith("{"), text
        found = json.loads(text)
        credited = found["number"] == "Moved" and found["agent"] in (
            "Likely",
            "Possible",
        )
        fine = credited and found["effect"]["helped"] and not found["cost"]
        assert code == (0 if fine else 1)
        return found

    def shown(self, today: str = SETTLED) -> str:
        return self.q("result", "--today", today)[1]


@pytest.fixture
def trial(q: Quality) -> Trial:
    return Trial(q)


# Planning


def test_a_random_split_gives_half_of_each_segment_to_the_agent(trial: Trial) -> None:
    code, output = trial.plan()
    assert code == 0, output
    groups = trial.groups()
    assert set(groups) == set(UNITS)
    for segment, size in (("easy", 16), ("hard", 8)):
        chosen = [u for u in UNITS if UNITS[u] == segment and groups[u] == "agent"]
        assert len(chosen) == size // 2
    assert "12 with the agent" in output and "groups.csv" in output
    assert "2027-03-09" in output, "the day the last results have settled"


def test_the_same_plan_keeps_its_split_and_a_new_one_is_counted(trial: Trial) -> None:
    trial.plan()
    first = trial.groups()
    code, output = trial.plan()
    assert code == 0 and "Already planned" in output and trial.groups() == first
    trial.q.write("trial.toml", TRIAL.replace("02-07", "02-14"))
    code, output = trial.plan()
    assert code == 0 and "2 times" in output


def test_a_split_file_someone_else_wrote_is_not_overwritten(trial: Trial) -> None:
    path = trial.q.write("groups.csv", "unit,group\nc00,agent\n")
    code, output = trial.plan()
    assert code == 2 and "groups.csv" in output and "Move it" in output
    assert path.read_text() == "unit,group\nc00,agent\n"


def test_a_random_split_after_the_start_is_refused(trial: Trial) -> None:
    code, output = trial.plan("2027-01-12")
    assert code == 2 and "start" in output and "before the trial" in output
    assert not (trial.q.folder / "groups.csv").exists()


def test_r5_the_smallest_change_is_stated_and_compared(q: Quality) -> None:
    _, precise = Trial(q, noise=0.02).plan()
    assert "Could detect" in precise and "Warning" not in precise
    assert "if it helps all campaigns about equally" in " ".join(precise.split())
    assert b"\r" not in (q.folder / "groups.csv").read_bytes()


def test_r5_a_trial_that_would_miss_a_worthwhile_change_warns(q: Quality) -> None:
    _, noisy = Trial(q, noise=0.6).plan()
    assert "Warning" in noisy and "10%" in noisy and "times as many" in noisy


def test_r5_too_few_units_can_never_answer(trial: Trial) -> None:
    trial.rows = [r for r in trial.rows if r["unit"] in ("c01", "c02", "c04", "c05")]
    trial.save()
    code, output = trial.plan()
    assert code == 0 and "too few" in output.lower() and "Warning" in output


def test_r5_too_few_units_warn_without_a_comparison_group_too(trial: Trial) -> None:
    trial.rows = [r for r in trial.rows if r["unit"] in ("c01", "c02", "c04", "c05")]
    trial.save()
    trial.q.write("trial.toml", TRIAL.replace('"random"', '"none"'))
    assert "Too few campaigns" in trial.plan()[1]


def test_no_comparison_group_is_named_before_the_trial(trial: Trial) -> None:
    trial.q.write("trial.toml", TRIAL.replace('"random"', '"none"'))
    code, output = trial.plan()
    assert code == 0 and "cause will stay unknown" in output
    assert not (trial.q.folder / "groups.csv").exists()


@pytest.mark.parametrize(
    ("old", "new", "expected"),
    [
        ('version = "v13"\n', "", ("trial.toml", "version is missing")),
        ("2027-01-11", '"January"', ("trial.toml", "start", "2027-01-31")),
        ("2027-02-07", "2027-01-01", ("trial.toml", "end", "after start")),
        ('"random"', '"half"', ("trial.toml", "split", '"matched"')),
        ("units =", "unitz =", ("trial.toml", "unitz", "units")),
    ],
)
def test_a_bad_trial_file_names_the_line(
    trial: Trial, old: str, new: str, expected: tuple[str, ...]
) -> None:
    trial.q.write("trial.toml", TRIAL.replace(old, new))
    code, output = trial.plan()
    assert code == 2 and all(part in output for part in expected), output


@pytest.mark.parametrize(
    ("place", "column", "value", "expected"),
    [
        (0, "date", "Jan 5", ("row 2", "date", "2027-01-31")),
        (1, "spend", "$40", ("row 3", "spend", "$40")),
        (2, "leads", "-1", ("row 4", "leads", "below 0")),
        (3, "unit", "", ("row 5", "unit")),
        (25, "segment", "medium", ("row 27", "segment", "one segment")),
        (25, "date", str(START - timedelta(days=50)), ("row 27", "twice")),
    ],
)
def test_a_bad_business_row_names_the_place(
    trial: Trial, place: int, column: str, value: str, expected: tuple[str, ...]
) -> None:
    trial.rows[place][column] = value
    trial.save()
    code, output = trial.plan()
    assert code == 2 and "business.csv" in output
    assert all(part in output for part in expected), output


def test_a_goal_without_a_measure_is_sent_back(trial: Trial) -> None:
    trial.q.write("goal.toml", GOAL)
    code, output = trial.plan()
    assert code == 2 and "[measure]" in output


# The answer


def test_a_real_effect_is_credited(trial: Trial) -> None:
    trial.plan()
    trial.run(effect=0.85)
    found = trial.result()
    assert (found["number"], found["agent"]) == ("Moved", "Likely")
    effect = found["effect"]
    assert effect["change"] == pytest.approx(-0.15, abs=0.02)
    assert effect["low"] < -0.15 < effect["high"] < 0
    shown = trial.shown()
    assert shown.startswith("MOVED, LIKELY THE AGENT   cost per qualified lead")
    assert "With the agent" in shown and "Without it" in shown
    assert "about 15% lower" in shown


def test_r1_a_season_that_moves_everyone_is_not_credited(trial: Trial) -> None:
    trial.plan()
    trial.run(season=0.8)
    found = trial.result()
    assert (found["number"], found["agent"]) == ("Moved", "Unlikely")
    assert "PROBABLY NOT THE AGENT" in trial.shown()
    assert "Don't credit the agent" in found["next"]


def test_r2_without_a_comparison_the_cause_is_unknown(trial: Trial) -> None:
    """The same season as above. A before-and-after look can't tell the difference."""
    trial.q.write("trial.toml", TRIAL.replace('"random"', '"none"'))
    trial.plan()
    trial.add(START, END + timedelta(days=1), lambda *_: {"spend": 900})
    found = trial.result()
    assert (found["number"], found["agent"]) == ("Moved", "Unknown")
    assert found["effect"] is None
    assert trial.shown().startswith("MOVED, CAUSE UNKNOWN")
    assert "at random" in found["next"]


def test_a_matched_group_is_only_possible(trial: Trial) -> None:
    trial.q.write("trial.toml", TRIAL.replace('"random"', '"matched"'))
    rows = [(u, "agent" if i % 2 else "usual") for i, u in enumerate(UNITS)]
    trial.q.rows("groups.csv", "unit,group", rows)
    assert trial.plan()[0] == 0
    trial.run(effect=0.8)
    assert trial.result()["agent"] == "Possible"
    assert "POSSIBLY THE AGENT" in trial.shown()


def test_an_agent_that_does_harm_is_named(trial: Trial) -> None:
    trial.plan()
    trial.run(effect=1.3)
    found = trial.result()
    assert (found["number"], found["agent"]) == ("Got worse", "Likely")
    assert not found["effect"]["helped"] and "Stop using v13" in found["next"]


def test_an_agent_that_softened_a_bad_season_gets_the_credit(trial: Trial) -> None:
    trial.plan()
    trial.run(effect=0.85, season=1.5)
    found = trial.result()
    assert found["number"] == "Got worse" and found["effect"]["helped"]
    assert "LESS THAN WITHOUT THE AGENT" in trial.shown()


def test_an_easier_mix_is_not_progress(trial: Trial) -> None:
    """Easy campaigns get four times the leads. No price changed anywhere."""

    def easier(unit: str, _: date) -> Mapping[str, object]:
        size, price = (80, 60) if UNITS[unit] == "easy" else (20, 140)
        return {"leads": size, "spend": size * price}

    trial.plan()
    trial.run(extra=easier)
    found = trial.result()
    assert found["number"] == "Didn't move enough"
    assert abs(found["with"]["change"]) < 0.02


def test_an_amount_per_unit_needs_no_bottom(trial: Trial) -> None:
    goal = MEASURE.replace('bottom = "leads"\n', "").replace("lower", "higher")
    trial.q.write("goal.toml", GOAL + goal)
    trial.plan()
    trial.run(effect=1.25)
    found = trial.result()
    assert (found["number"], found["agent"]) == ("Moved", "Likely")
    assert found["with"]["change"] == pytest.approx(0.25, abs=0.03)
    assert "for every 30 days" in trial.shown()


# R3. Results that arrive late


def test_r3_nothing_is_shown_while_the_trial_runs(trial: Trial) -> None:
    trial.plan()
    trial.run(effect=0.5)
    found = trial.result("2027-02-01")
    assert found["number"] == "Can't tell yet" and found["effect"] is None
    assert "2027-02-07" in found["next"]
    assert not list((trial.q.folder / "decisions").glob("*result*"))


def test_r3_unsettled_results_are_left_out_and_counted(trial: Trial) -> None:
    trial.plan()
    # Too few leads so far in the last week, because sales hasn't looked yet.
    late = START + timedelta(days=21)
    trial.run(extra=lambda _, day: {"leads": 2} if day > late else {})
    found = trial.result("2027-03-02")
    assert found["unsettled_days"] == 7
    assert "7 days of results that haven't settled" in trial.shown("2027-03-02")
    assert found["number"] == "Didn't move enough", "the unsettled week is ignored"


def test_r3_late_results_update_the_first_answer_once(trial: Trial) -> None:
    trial.plan()
    trial.run()
    decisions = trial.q.folder / "decisions"
    first = trial.result("2027-03-02")
    assert trial.result("2027-03-04") == first | {"next": first["next"]}
    assert "2027-03-09" in first["next"]
    assert len(list(decisions.glob("*result*"))) == 1

    final = trial.result()
    assert final["unsettled_days"] == 0 and "Updates the first answer" in str(
        final["notes"]
    )
    assert trial.result() == final
    assert len(list(decisions.glob("*result*"))) == 2

    for row in trial.rows[-24:]:
        row["leads"] = 40
    trial.save()
    again = trial.result("2027-04-01")
    assert again["with"] == final["with"] and "changed again" in str(again["notes"])
    assert len(list(decisions.glob("*result*"))) == 2


# R4 and R6


def test_r4_a_gain_that_breaks_a_watch_measure_has_a_cost(trial: Trial) -> None:
    trial.plan()
    groups = trial.groups()

    def fewer(unit: str, _: date) -> Mapping[str, object]:
        if groups[unit] != "agent":
            return {}
        price = 60 if UNITS[unit] == "easy" else 140
        return {"leads": 16, "spend": 16 * price * 0.8}

    trial.run(extra=fewer)
    found = trial.result()
    assert (found["number"], found["agent"]) == ("Moved", "Likely")
    assert found["cost"] == ["qualified leads"]
    shown = trial.shown()
    assert "AT A COST" in shown and "-20% (allowed -5%)" in shown
    assert "worth" in found["next"]


@pytest.mark.parametrize(("used", "tested"), [(1, False), (8, True)])
def test_r6_ignored_advice_means_the_agent_was_not_tested(
    trial: Trial, used: int, tested: bool
) -> None:
    trial.q.write("trial.toml", TRIAL + "advice_used = 0.5\n")
    trial.plan()
    trial.run(effect=0.8, extra=lambda *_: {"advice": 10, "advice_used": used})
    found = trial.result()
    assert found["tested"] is tested
    shown = trial.shown()
    assert ("NOT REALLY TESTED" in shown) is not tested
    assert f"{used * 48} of 480 suggestions" in shown
    if not tested:
        assert found["agent"] == "Unknown"


# Gaps and changes


def test_a_unit_without_results_is_missing_and_never_zero(trial: Trial) -> None:
    trial.plan()
    trial.run(effect=0.8)
    trial.rows = [
        r
        for r in trial.rows
        if r["unit"] != "c03" or str(r["date"]) < str(START.isoformat())
    ]
    trial.save()
    found = trial.result()
    assert found["number"] == "Can't tell yet"
    assert "c03" in str(found["missing"]) and "0" in str(found["missing"])


def test_an_empty_settled_value_is_missing(trial: Trial) -> None:
    trial.plan()
    trial.run()
    trial.rows[-1]["leads"] = ""
    trial.save()
    found = trial.result()
    assert found["number"] == "Can't tell yet" and "leads" in str(found["missing"])


def test_data_that_stops_early_is_noticed(trial: Trial) -> None:
    trial.plan()
    trial.run(effect=0.8, stop=START + timedelta(days=14))
    found = trial.result()
    assert found["number"] == "Can't tell yet"
    assert "stops on 2027-01-24" in str(found["missing"])


def test_units_that_joined_later_are_left_out_and_counted(trial: Trial) -> None:
    trial.plan()
    trial.run()
    new = trial.rows[-1] | {"unit": "z99", "spend": 1}
    trial.rows.append(new)
    trial.save()
    found = trial.result()
    assert found["newcomers"] == 1
    assert "1 of the campaigns" in trial.shown()


@pytest.mark.parametrize(
    ("file", "old", "new", "named"),
    [
        (
            "goal.toml",
            "worthwhile = 0.10\nsettles",
            "worthwhile = 0.01\nsettles",
            "measure",
        ),
        ("goal.toml", "allowed_drop = 0.05", "allowed_drop = 0.50", "watch"),
        ("trial.toml", "02-07", "01-31", "trial.toml"),
        ("groups.csv", "agent", "usual", "groups.csv"),
    ],
)
def test_changing_the_plan_afterwards_is_noticed(
    trial: Trial, file: str, old: str, new: str, named: str
) -> None:
    trial.plan()
    trial.run()
    path = trial.q.folder / file
    path.write_text(path.read_text().replace(old, new, 1))
    found = trial.result()
    assert found["number"] == "Can't tell yet" and named in found["next"]


def test_a_result_without_a_plan_is_refused(trial: Trial) -> None:
    code, output = trial.q("result", "--today", SETTLED)
    assert code == 2 and "plan-trial" in output


@pytest.mark.parametrize("behaved", [True, False])
def test_both_answers_decide_what_comes_next(trial: Trial, behaved: bool) -> None:
    """Better behavior without a better number means the guess behind it is wrong."""
    trial.plan()
    trial.run()
    if behaved:
        cases = [*(f"g{i}" for i in range(6)), "p0", "p1"]
        trial.q("lock")
        trial.q.passes("v12", {c: 1 if c[0] == "g" else 5 for c in cases})
        trial.q.passes("v13", dict.fromkeys(cases, 5))
        assert trial.q.compare()["verdict"] == "Safe to trial"
    assert ("because" in trial.result()["next"]) is behaved


def test_a_saved_plan_can_be_shown_again_after_the_start(trial: Trial) -> None:
    trial.plan()
    code, output = trial.plan("2027-02-20")
    assert code == 0 and "Already planned" in output


def test_check_covers_the_trial_files(trial: Trial) -> None:
    code, output = trial.q("check")
    assert code == 0 and "a trial of 24 campaigns" in output
    trial.rows[0]["spend"] = "$40"
    trial.save()
    code, output = trial.q("check")
    assert code == 2 and "business.csv, row 2" in output


def test_ranges_and_zeros_read_naturally(trial: Trial) -> None:
    trial.plan()
    trial.run(effect=0.8)
    shown = trial.shown()
    assert re.search(r"about \d+% lower, likely between \d+% and \d+% lower", shown)
    assert "qualified leads 0% (allowed -5%)" in shown and "-0%" not in shown


def watch_complaints(trial: Trial) -> None:
    text = (GOAL + MEASURE).replace('column = "leads"', 'column = "complaints"')
    trial.q.write("goal.toml", text.replace("allowed_drop", "allowed_rise"))


@pytest.mark.parametrize(
    ("before", "agent", "usual", "over"),
    [
        (0, 40, 0, True),  # from nothing to a lot, only with the agent
        (0, 2, 2, False),  # it started for everyone
        (0, 0, 0, False),
        (3, 3, 0, False),  # it stopped, but only without the agent
        (3, 9, 0, True),
        (3, 0, 0, False),  # it stopped for everyone
        (3, 1, 0, False),  # it nearly stopped, with the agent too
    ],
)
def test_r4_a_watch_measure_that_was_zero_still_counts(
    trial: Trial, before: int, agent: int, usual: int, over: bool
) -> None:
    watch_complaints(trial)
    trial.rows = [row | {"complaints": before} for row in trial.rows]
    trial.save()
    trial.plan()
    groups = trial.groups()
    trial.run(
        effect=0.8,
        extra=lambda unit, _: {
            "complaints": agent if groups[unit] == "agent" else usual
        },
    )
    found = trial.result()
    assert bool(found["cost"]) is over
    if (before, over) == (0, True):
        assert "from 0 to" in trial.shown()


@pytest.mark.parametrize("agent", [0, 1])
def test_r4_a_drop_everyone_had_is_not_a_cost(trial: Trial, agent: int) -> None:
    """Signups closed for the season, so they fell to 0 in both groups."""
    text = (GOAL + MEASURE).replace('column = "leads"', 'column = "signups"')
    trial.q.write("goal.toml", text)
    trial.rows = [row | {"signups": 3} for row in trial.rows]
    trial.save()
    trial.plan()
    groups = trial.groups()
    trial.run(
        effect=0.8,
        extra=lambda unit, _: {"signups": agent if groups[unit] == "agent" else 0},
    )
    assert trial.result()["cost"] == []


def test_a_measure_that_adds_up_to_zero_has_no_answer(trial: Trial) -> None:
    trial.plan()
    trial.run(extra=lambda *_: {"leads": 0})
    found = trial.result()
    assert found["number"] == "Can't tell yet" and "leads adds up to 0" in found["next"]


def test_giants_widen_the_range(q: Quality) -> None:
    """Two campaigns with nearly all the money tell less than twenty-four equal ones."""
    widths = []
    for giant in (1, 40):
        trial = Trial(q, noise=0.1)
        for row in trial.rows:
            if row["unit"] in ("c01", "c02"):
                row |= {"spend": float(str(row["spend"])) * giant, "leads": 20 * giant}
        trial.save()
        trial.plan()
        trial.run(
            extra=lambda unit, _, giant=giant: (
                {"spend": 1200 * giant, "leads": 20 * giant}
                if unit in ("c01", "c02")
                else {}
            )
        )
        effect = trial.result()["effect"]
        widths.append(effect["high"] - effect["low"])
        for path in (q.folder / "decisions").glob("*"):
            path.unlink()
    assert widths[1] > 1.5 * widths[0]


def test_too_few_units_give_no_answer_however_large_the_change(trial: Trial) -> None:
    few = [f"c{i:02d}" for i in range(24) if i % 3][:8]
    trial.rows = [row for row in trial.rows if row["unit"] in few]
    trial.save()
    trial.plan()
    trial.run(effect=0.5)
    trial.rows = [row for row in trial.rows if row["unit"] in few]
    trial.save()
    found = trial.result()
    assert (found["number"], found["agent"]) == ("Can't tell yet", "Can't tell yet")
    assert "at least 5" in str(found["notes"])


# Found by the reviews before release


def test_r4_a_broken_watch_measure_is_never_quiet(trial: Trial) -> None:
    """Everyone got cheaper. Only the agent's group also lost leads."""
    trial.plan()
    groups = trial.groups()

    def fewer(unit: str, _: date) -> Mapping[str, object]:
        leads = 14 if groups[unit] == "agent" else 20
        price = (60 if UNITS[unit] == "easy" else 140) * 0.7
        return {"leads": leads, "spend": leads * price}

    trial.run(extra=fewer)
    found = trial.result()
    assert (found["number"], found["agent"]) == ("Moved", "Unlikely")
    assert found["cost"] == ["qualified leads"]
    shown = trial.shown()
    assert "AT A COST" in shown.splitlines()[0]
    assert "gain" not in found["next"] or "no clear gain" in found["next"]
    assert "qualified leads" in found["next"]
    assert "next to the other group" in shown


def test_r6_missing_advice_columns_are_noticed_before_the_trial(trial: Trial) -> None:
    trial.q.write("trial.toml", TRIAL + "advice_used = 0.5\n")
    code, output = trial.plan()
    assert code == 0 and "advice_used" in output and "business.csv" in output


def test_check_reads_the_groups_too(trial: Trial) -> None:
    trial.q.write("trial.toml", TRIAL.replace('"random"', '"matched"'))
    trial.q.write("groups.csv", "unit,group\nc01,agent\nc01,agent\nc02,robot\n")
    code, output = trial.q("check")
    assert code == 2 and "groups.csv" in output and "robot" in output


def test_a_total_of_zero_names_the_file_and_the_fix(trial: Trial) -> None:
    trial.plan()
    trial.run(extra=lambda unit, day: {"leads": 0})
    step = trial.result()["next"]
    assert "business.csv" in step and "leads" in step


PER_UNIT = MEASURE.replace('bottom = "leads"\n', "").split("[[watch]]")[0]


def without_rows(
    trial: Trial, group: str, first: date, last: date, plan_first: bool = True
) -> None:
    """The export lost these weeks for one of the groups. The agent does nothing."""
    trial.q.write("goal.toml", GOAL + PER_UNIT)
    trial.plan()
    trial.run()
    groups = trial.groups()
    trial.rows = [
        row
        for row in trial.rows
        if groups[str(row["unit"])] != group
        or not first <= date.fromisoformat(str(row["date"])) <= last
    ]
    trial.save()


@pytest.mark.parametrize("group", ["agent", "usual"])
@pytest.mark.parametrize("weeks", [-2, 2])
def test_r5_rows_missing_from_one_group_give_no_answer(
    trial: Trial, group: str, weeks: int
) -> None:
    first = START + timedelta(weeks=weeks)
    without_rows(trial, group, first, first + timedelta(days=13))
    found = trial.result()
    assert found["number"] == found["agent"] == "Can't tell yet"
    told = " ".join(found["missing"])
    assert "24 of 48" in told and "48 of 48" in told and "0" in told


def test_r5_a_few_missing_rows_are_a_note_in_either_period(trial: Trial) -> None:
    trial.q.write("goal.toml", GOAL + PER_UNIT)
    trial.plan()
    trial.run()
    early = next(
        i
        for i, row in enumerate(trial.rows)
        if row["date"] == START - timedelta(days=1)
    )
    del trial.rows[early]
    trial.save()
    assert "1 of 192" in " ".join(trial.result()["notes"])


def test_r5_five_weekly_rows_against_four_is_not_a_change(trial: Trial) -> None:
    """A trial of 31 days can hold five weekly rows, and the days before it four."""
    trial.q.write("goal.toml", GOAL + PER_UNIT)
    text = TRIAL.replace("2027-01-11", "2027-01-17").replace("2027-02-07", "2027-02-14")
    trial.q.write("trial.toml", text)
    trial.plan()
    trial.run(stop=END + timedelta(days=8))
    found = trial.result("2027-03-20")
    assert found["number"] == "Didn't move enough"
    assert abs(found["with"]["change"]) < 0.05


def test_r2_groups_picked_again_after_the_start_are_refused(trial: Trial) -> None:
    trial.q.write("trial.toml", TRIAL.replace('"random"', '"matched"'))
    names = sorted(UNITS)
    pick = lambda half: [(u, "agent" if u in half else "usual") for u in names]  # noqa: E731
    trial.q.rows("groups.csv", "unit,group", pick(names[::2]))
    trial.plan()
    trial.run(effect=0.8)
    trial.q.rows("groups.csv", "unit,group", pick(names[1::2]))
    step = trial.result()["next"]
    assert "groups.csv changed" in step and "starts after 2027-02-07" in step
    code, output = trial.plan("2027-02-10")
    assert code == 2 and "groups.csv" in output and "started on 2027-01-11" in output
    trial.q.rows("groups.csv", "unit,group", pick(names[::2]))
    assert trial.result()["agent"] == "Possible"


def test_r2_planning_a_later_trial_does_not_reopen_this_one(trial: Trial) -> None:
    matched = TRIAL.replace('"random"', '"matched"')
    later = matched.replace("2027-01-11", "2027-02-08").replace("02-07", "03-07")
    names = sorted(UNITS)
    pick = lambda half: [(u, "agent" if u in half else "usual") for u in names]  # noqa: E731
    trial.q.write("trial.toml", matched)
    trial.q.rows("groups.csv", "unit,group", pick(names[::2]))
    trial.plan()
    trial.run(effect=0.8)
    trial.q.write("trial.toml", later)
    code, output = trial.plan("2027-01-20")
    assert code == 0, output

    trial.q.write("trial.toml", matched)
    trial.q.rows("groups.csv", "unit,group", pick(names[1::2]))
    code, output = trial.plan("2027-01-20")
    assert code == 2 and "started on 2027-01-11" in output
    # The first trial can still be read with its own rules.
    trial.q.rows("groups.csv", "unit,group", pick(names[::2]))
    assert trial.result()["agent"] == "Possible"


def test_r2_a_plan_that_was_replaced_is_never_read_again(trial: Trial) -> None:
    """Two saved plans for the same weeks would allow a choice after the results."""
    matched = TRIAL.replace('"random"', '"matched"')
    names = sorted(UNITS)
    pick = lambda half: [(u, "agent" if u in half else "usual") for u in names]  # noqa: E731
    trial.q.write("trial.toml", matched)
    for half in (names[::2], names[1::2]):
        trial.q.rows("groups.csv", "unit,group", pick(half))
        assert trial.plan()[0] == 0
    trial.run(effect=0.8)
    trial.q.rows("groups.csv", "unit,group", pick(names[::2]))
    assert "groups.csv changed" in trial.result()["next"]
    assert trial.plan("2027-01-20")[0] == 2


@pytest.mark.parametrize("bottom", ["", 'bottom = "leads"'])
def test_r5_a_business_that_works_on_weekdays_has_no_gaps(
    trial: Trial, bottom: str
) -> None:
    """Monday to Sunday, 12 days. The 12 days before hold fewer working days."""
    text = TRIAL.replace("02-07", "01-22")
    trial.q.write("trial.toml", text)
    trial.q.write("goal.toml", GOAL + (MEASURE if bottom else PER_UNIT))
    rng = random.Random(3)
    first, last = date(2026, 12, 1), date(2027, 1, 22)
    days = [first + timedelta(days=n) for n in range((last - first).days + 1)]
    trial.rows = [
        {
            "date": day,
            "unit": unit,
            "segment": segment,
            "spend": round(1000 * rng.lognormvariate(0, 0.05), 2),
            "leads": 20,
        }
        for day in days
        if day.weekday() < 5
        for unit, segment in UNITS.items()
    ]
    trial.save()
    trial.plan()
    found = trial.result("2027-03-20")
    assert found["missing"] == [] and found["notes"] == []
    assert found["number"] == "Didn't move enough"
    assert abs(found["with"]["change"]) < 0.05


def test_a_trial_that_ends_on_a_day_off_can_be_read(trial: Trial) -> None:
    """The last rows are from Friday, and the trial ends on Sunday."""
    trial.rows = [
        row | {"date": day, "spend": row["spend"]}
        for row in trial.rows[: len(UNITS)]
        for day in (date(2026, 12, 1) + timedelta(days=n) for n in range(67))
        if day.weekday() < 5
    ]
    trial.save()
    trial.plan()
    assert date(2027, 2, 7).weekday() == 6 and max(r["date"] for r in trial.rows) < END  # type: ignore[type-var]
    assert trial.result()["missing"] == []


def test_a_noisy_history_never_stops_the_plan(q: Quality) -> None:
    """The smallest visible change can round to 100%, which has no logarithm."""
    trial = Trial(q, noise=6)
    trial.q.write("goal.toml", GOAL + PER_UNIT)
    code, output = trial.plan()
    assert code == 0 and "times as many campaigns" in output


def test_r2_an_answer_counts_earlier_plans_for_the_same_version(trial: Trial) -> None:
    trial.q.write("trial.toml", TRIAL.replace("02-07", "02-14"))
    trial.plan()
    trial.q.write("trial.toml", TRIAL)
    trial.plan()
    trial.run(effect=0.7)
    assert "v13 was planned 2 times" in " ".join(trial.shown().split())


def test_an_answer_for_another_day_says_so(trial: Trial) -> None:
    trial.plan()
    trial.run(effect=0.8)
    assert f"as of {SETTLED}" in trial.shown()


def test_one_unit_never_gets_a_range(trial: Trial) -> None:
    """With one desk the range came out as "between 46% and 46%", as if it were sure."""
    trial.rows = [row for row in trial.rows if row["unit"] == "c01"]
    trial.save()
    trial.q.write("trial.toml", TRIAL.replace('"random"', '"none"'))
    trial.plan()
    half = {"spend": 600}  # half of its usual 20 leads at 60
    trial.add(START, END + timedelta(days=1), lambda unit, day: half)
    trial.rows = [row for row in trial.rows if row["unit"] == "c01"]
    trial.save()
    text = trial.shown()
    assert "Too few campaigns" in text and "likely between" not in text
    side = trial.result()["with"]
    assert side["change"] < 0 and side["low"] is None and side["high"] is None


@pytest.mark.parametrize(
    ("end", "warned"), [("2027-02-05", True), ("2027-02-07", False)]
)
def test_a_trial_of_uneven_weeks_warns(trial: Trial, end: str, warned: bool) -> None:
    """Six days are compared with six others, which hold different weekdays."""
    trial.q.write("trial.toml", TRIAL.replace("2027-02-07", end))
    code, output = trial.plan()
    assert code == 0, output
    assert ("isn't a whole number of weeks" in output) is warned
    assert ("2027-02-07" in output) is True


def test_a_long_trial_may_end_on_any_day(trial: Trial) -> None:
    trial.q.write("trial.toml", TRIAL.replace("2027-02-07", "2027-02-10"))
    assert "whole number of weeks" not in trial.plan()[1]


def test_a_number_that_is_final_the_same_day_says_what_to_write(trial: Trial) -> None:
    goal = (GOAL + MEASURE).replace("settles_after_days = 30", "settles_after_days = 0")
    trial.q.write("goal.toml", goal)
    code, output = trial.plan()
    assert code == 2 and "Use 1 if a result is final the same day" in output


@pytest.mark.parametrize("alone", ["agent", "usual"])
def test_one_unit_against_many_gets_a_plain_answer(trial: Trial, alone: str) -> None:
    """It said "float division by zero" and sent people to check a column."""
    keep = [unit for unit in UNITS if UNITS[unit] == "easy"][:9]
    trial.rows = [row for row in trial.rows if row["unit"] in keep]
    trial.save()
    many = "usual" if alone == "agent" else "agent"
    trial.q.write("trial.toml", TRIAL.replace('"random"', '"matched"'))
    groups = [[unit, alone if unit == keep[0] else many] for unit in keep]
    trial.q.rows("groups.csv", "unit,group", groups)
    trial.plan()
    trial.run(effect=0.5)
    trial.rows = [row for row in trial.rows if row["unit"] in keep]
    trial.save()
    text = trial.shown()
    assert "division" not in text and "Use at least 5 in each group" in text
    assert (trial.result()["number"], trial.result()["agent"]) == (
        "Can't tell yet",
    ) * 2
