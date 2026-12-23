"""Turn a goal into checked files, compare two versions of an agent, then check
whether the business number moved and whether the agent moved it.

Reads plain files in a `quality/` folder. Uses only the standard library.
Never deploys, spends money or contacts a service. A verdict is advice.
"""

from __future__ import annotations

import sys

if sys.version_info < (3, 11):  # noqa: UP036, macOS ships 3.9 as python3
    found = ".".join(str(part) for part in sys.version_info[:2])
    sys.exit(
        f"This needs Python 3.11 or newer and found {found}. Run it with a newer one, "
        "such as python3.12, or with: uv run --python 3.12 quality.py"
    )

import argparse
import csv
import difflib
import hashlib
import io
import json
import math
import re
import textwrap
import tomllib
from collections import Counter
from collections.abc import Iterable, Iterator, Mapping, Sequence
from contextlib import suppress
from dataclasses import asdict, dataclass, field, replace
from datetime import UTC, date, datetime, timedelta
from functools import partial
from pathlib import Path
from statistics import NormalDist, fmean, median_low, variance
from typing import Any

Json = dict[str, Any]
Values = Mapping[int, float | None]  # run number to result, None if unknown

SAFE = "Safe to trial"
STOP = "Don't ship"
ASK = "Your call"
SMALL = "No worthwhile gain"
UNCLEAR = "Can't tell yet"

ROLES = ("goal", "protect")
RUNS = 5  # runs of every case in one round
ROUNDS = 3
RECHECK = 20  # fresh runs of a case that got worse
MOST_RUNS = 1000  # a higher run number is a timestamp or a typing error
GROUP = 3  # cases in a group. With fewer, one odd case would speak for the group.
# The chance of a lucky gain in one round. In simulations, an unchanged agent then
# looks better in about 2% of comparisons, even after three rounds.
LUCK = 0.0082
# The chance of a false alarm in each place that looks for a loss: the cases that were
# run again, the groups, the protected cases together. All of them stay under 5% in
# simulations. It is higher than LUCK because one question too many costs less than
# missing a loss.
HARM = 0.03


class FileProblem(Exception):
    """Something a person has to fix in a file. Exit code 2."""


class Problems:
    """Collect every problem first, so one run shows everything to fix."""

    def __init__(self) -> None:
        self.found: list[str] = []

    def add(self, where: str, what: str, fix: str) -> None:
        self.found.append(f"{where}: {what} {fix}".strip())

    def stop(self) -> None:
        if self.found:
            raise FileProblem("\n".join(self.found))


@dataclass(frozen=True)
class Check:
    """A check the change should improve, or a limit it must never break."""

    id: str
    says: str
    judged_by: str
    kind: str = "pass-fail"
    worthwhile: float = 0.0
    better: str = "higher"
    unit: str = ""
    # Reasons and examples explain a rule. Rewording them doesn't change it.
    because: str = field(default="", compare=False)
    good: str = field(default="", compare=False)
    bad: str = field(default="", compare=False)


@dataclass(frozen=True)
class Measure:
    """The business number. `top` divided by `bottom`, or `top` per unit without it."""

    name: str
    top: str
    better: str
    worthwhile: float
    settles_after_days: int
    bottom: str = ""


@dataclass(frozen=True)
class Watch:
    """A business number that has to hold while the measure improves."""

    name: str
    column: str
    allowed_drop: float | None = None
    allowed_rise: float | None = None


@dataclass(frozen=True)
class Goal:
    text: str = field(compare=False)
    checks: tuple[Check, ...]
    limits: tuple[Check, ...]
    repeatable: bool = False
    grader_examples: int = 30
    grader_agreement: float = 0.9
    measure: Measure | None = field(default=None, compare=False)
    watch: tuple[Watch, ...] = field(default=(), compare=False)
    runs_needed: int = RUNS

    @property
    def judged(self) -> dict[str, Check]:
        return {c.id: c for c in (*self.checks, *self.limits)}


@dataclass(frozen=True)
class Case:
    role: str
    group: str = ""
    why: str = field(default="", compare=False)
    checks: frozenset[str] = frozenset()  # empty means every check applies


Cases = Mapping[str, Case]


@dataclass(frozen=True)
class Runs:
    """One results file."""

    name: str
    path: Path
    values: Mapping[tuple[str, str], Values]
    unreviewed: frozenset[tuple[str, str, int]] = frozenset()

    def of(self, case: str, check: str) -> Values:
        return self.values.get((case, check), {})

    def known(self, case: str, check: str) -> list[float]:
        return [v for v in self.of(case, check).values() if v is not None]

    @property
    def last(self) -> int:
        return max((run for runs in self.values.values() for run in runs), default=0)

    def evidence(self) -> Json:
        """Every result in a compact form, so a later change can be noticed."""
        found: Json = {}
        for (case, check), runs in sorted(self.values.items()):
            listed = [runs.get(run) for run in range(1, max(runs) + 1)]
            found.setdefault(check, {})[case] = listed
        return found


@dataclass(frozen=True)
class Version:
    name: str
    main: Runs
    recheck: Runs


def applies(goal: Goal, case: Case) -> list[str]:
    """Limits always apply. A case may name the checks that fit it."""
    checks = [c.id for c in goal.checks if not case.checks or c.id in case.checks]
    return checks + [limit.id for limit in goal.limits]


# Reading files


def near(word: str, options: Iterable[str]) -> str:
    match = difflib.get_close_matches(word, list(options), n=1)
    return f"Did you mean '{match[0]}'?" if match else ""


def read_text(path: Path, fix: str) -> str:
    try:
        return path.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        raise FileProblem(f"{path}: not found. {fix}") from None
    except (OSError, UnicodeDecodeError) as error:
        raise FileProblem(f"{path}: can't be read ({error}). Save as UTF-8.") from None


def table(
    text: str, path: Path, columns: Sequence[str], problems: Problems
) -> Iterator[tuple[int, dict[str, str]]]:
    """Yield the row number a spreadsheet shows, and the values by column."""
    csv.field_size_limit(2**31 - 1)  # an extra column may hold a whole transcript
    reader = csv.reader(io.StringIO(text, newline=""))
    header = [name.strip() for name in next(reader, [])]
    if absent := [name for name in columns if name not in header]:
        problems.add(
            f"{path}, row 1",
            f"missing column {', '.join(absent)}.",
            f"The first row should be {','.join(columns)}, separated by commas.",
        )
        return
    for number, cells in enumerate(reader, start=2):
        if not any(cell.strip() for cell in cells):
            continue
        if len(cells) != len(header):
            problems.add(
                f"{path}, row {number}",
                f"has {len(cells)} values but the first row has {len(header)}.",
                "Put quotes around any value that contains a comma.",
            )
            continue
        yield number, dict(zip(header, (c.strip() for c in cells), strict=True))


def optional_table(
    path: Path, columns: Sequence[str], problems: Problems
) -> Iterator[tuple[int, dict[str, str]]]:
    if path.exists():
        yield from table(read_text(path, ""), path, columns, problems)


def run_number(text: str) -> int:
    return int(text) if text.isdecimal() and text.isascii() else 0


TOP_KEYS = (
    "goal",
    "owner",
    "repeatable",
    "measure",
    "watch",
    "check",
    "limit",
    "grader_test",
)
SHARE = "share"  # a number above 0 and up to 1
DAY = "day"
DIRECTIONS = ("higher", "lower")
CHECK_KEYS: Mapping[str, object] = {
    "id": str,
    "says": str,
    "because": str,
    "good": str,
    "bad": str,
    "kind": ("pass-fail", "number"),
    "unit": str,
    "better": DIRECTIONS,
    "worthwhile": SHARE,
    "judged_by": ("code", "person", "ai"),
}
LIMIT_KEYS = {
    key: CHECK_KEYS[key]
    for key in ("id", "says", "because", "good", "bad", "judged_by")
}
MEASURE_KEYS: Mapping[str, object] = {
    "name": str,
    "top": str,
    "bottom": str,
    "better": DIRECTIONS,
    "worthwhile": SHARE,
    "settles_after_days": int,
}
WATCH_KEYS: Mapping[str, object] = {
    "name": str,
    "column": str,
    "allowed_drop": SHARE,
    "allowed_rise": SHARE,
}
SPLITS = ("random", "matched", "none")
TRIAL_KEYS: Mapping[str, object] = {
    "version": str,
    "start": DAY,
    "end": DAY,
    "split": SPLITS,
    "units": str,
    "advice_used": SHARE,
}


def read_entry(
    where: str,
    raw: object,
    keys: Mapping[str, object],
    required: Iterable[str],
    problems: Problems,
) -> Json:
    """Keep the valid settings of one table and report the rest."""
    if not isinstance(raw, dict):
        problems.add(where, "should be a table.", "Put its name in square brackets.")
        return {}
    clean: Json = {}
    for key, value in raw.items():
        kind = keys.get(key)
        if kind is None:
            hint = near(key, keys) or f"Use {', '.join(keys)}."
            problems.add(where, f"'{key}' isn't a known setting.", hint)
        elif isinstance(kind, tuple):
            if value in kind:
                clean[key] = value
            else:
                options = " or ".join(f'"{option}"' for option in kind)
                problems.add(where, f"{key} is {value!r}.", f"Use {options}.")
        elif kind is SHARE:
            if type(value) in (int, float) and 0 < value <= 1:
                clean[key] = float(value)
            else:
                fix = "Use a share above 0 and up to 1, such as 0.05 for 5%."
                problems.add(where, f"{key} is {value!r}.", fix)
        elif kind is DAY:
            if type(value) is date:
                clean[key] = value
            else:
                fix = "Use a date without quotes, such as 2027-01-31."
                problems.add(where, f"{key} is {value!r}.", fix)
        elif kind is int:
            if type(value) is int and value > 0:
                clean[key] = value
            else:
                fix = "Use a whole number above 0."
                if key == "settles_after_days" and value == 0:
                    fix += " Use 1 if a result is final the same day."
                problems.add(where, f"{key} is {value!r}.", fix)
        elif isinstance(value, str) and value.strip():
            clean[key] = value.strip()
        else:
            problems.add(where, f"{key} is empty.", "Write it as text in quotes.")
    for key in required:
        if key not in raw:
            problems.add(where, f"{key} is missing.", f"Add a line {key} = ...")
    return clean


def parse_measure(
    raw: Json, path: Path, problems: Problems
) -> tuple[Measure | None, list[Watch]]:
    measure, watch = None, []
    if "measure" in raw:
        required = ("name", "top", "better", "worthwhile", "settles_after_days")
        where = f"{path}, measure"
        clean = read_entry(where, raw["measure"], MEASURE_KEYS, required, problems)
        if set(required) <= clean.keys():
            measure = Measure(**clean)
    listed = raw.get("watch", [])
    for number, entry in enumerate(listed if isinstance(listed, list) else [listed], 1):
        label = entry.get("name", number) if isinstance(entry, dict) else number
        where = f"{path}, watch {label}"
        clean = read_entry(where, entry, WATCH_KEYS, ("name", "column"), problems)
        bounds = {"allowed_drop", "allowed_rise"}
        if isinstance(entry, dict) and len(bounds & entry.keys()) != 1:
            problems.add(
                where,
                "needs one of allowed_drop or allowed_rise.",
                "Say how far it may move in the bad direction, such as 0.05.",
            )
        elif {"name", "column"} <= clean.keys():
            watch.append(Watch(**clean))
    return measure, watch


def parse_goal(text: str, path: Path, problems: Problems) -> Goal:
    try:
        raw = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise FileProblem(f"{path}: {error}. Fix that line.") from None
    for key in raw:
        if key not in TOP_KEYS:
            hint = near(key, TOP_KEYS) or f"Use {', '.join(TOP_KEYS)}."
            problems.add(str(path), f"'{key}' isn't a known section.", hint)
    groups: dict[str, list[Check]] = {"check": [], "limit": []}
    seen: set[str] = set()
    for name, keys, required in (
        ("check", CHECK_KEYS, ("id", "says", "kind", "worthwhile", "judged_by")),
        ("limit", LIMIT_KEYS, ("id", "says", "judged_by")),
    ):
        listed = raw.get(name, [])
        if not isinstance(listed, list):
            fix = f"Write [[{name}]] with two brackets on each side."
            problems.add(str(path), f"[{name}] would be ignored.", fix)
            listed = [listed]
        for number, entry in enumerate(listed, 1):
            label = entry.get("id", number) if isinstance(entry, dict) else number
            where = f"{path}, {name} {label}"
            clean = read_entry(where, entry, keys, required, problems)
            if clean.get("id") in seen:
                problems.add(where, "this id is used twice.", "Give each its own id.")
            if clean.get("kind") == "number" and "better" not in clean:
                problems.add(where, "better is missing.", 'Add better = "lower".')
            if (clean.get("kind"), clean.get("judged_by")) == ("number", "ai"):
                problems.add(
                    where,
                    "an AI's number can't be tested against a person's labels.",
                    'Ask it a yes-or-no question with kind = "pass-fail", or let code '
                    "or a person give the number.",
                )
            if {"id", "says", "judged_by"} <= clean.keys():
                seen.add(clean["id"])
                groups[name].append(Check(**clean))
    if not raw.get("check"):
        problems.add(str(path), "has no [[check]].", "Add at least one.")
    if not isinstance(raw.get("repeatable", False), bool):
        problems.add(str(path), "repeatable isn't true or false.", "Remove the quotes.")
    bar = read_entry(
        f"{path}, grader_test",
        raw.get("grader_test", {}),
        {"examples": int, "agreement": SHARE},
        (),
        problems,
    )
    measure, watch = parse_measure(raw, path, problems)
    return Goal(
        text=text,
        checks=tuple(groups["check"]),
        limits=tuple(groups["limit"]),
        repeatable=raw.get("repeatable") is True,
        grader_examples=bar.get("examples", 30),
        grader_agreement=bar.get("agreement", 0.9),
        measure=measure,
        watch=tuple(watch),
        runs_needed=2 if raw.get("repeatable") is True else RUNS,
    )


def parse_cases(text: str, path: Path, goal: Goal, problems: Problems) -> Cases:
    cases: dict[str, Case] = {}
    checks = {check.id for check in goal.checks}
    for number, row in table(text, path, ("case", "role", "group", "why"), problems):
        where, name = f"{path}, row {number}", row["case"]
        named = frozenset(re.split(r"[\s;,]+", row.get("checks", ""))) - {""}
        if not name:
            problems.add(f"{where}, column case", "is empty.", "Name the case.")
        elif name in cases:
            fix = "Remove one or rename it."
            problems.add(f"{where}, column case", f"'{name}' is listed twice.", fix)
        elif row["role"] not in ROLES:
            problems.add(
                f"{where}, column role",
                f"'{row['role']}' isn't a role.",
                "Use goal for a case the change should improve, "
                "or protect for one that must keep working.",
            )
        elif unknown := named - checks:
            word = min(unknown)
            hint = near(word, checks) or f"Use {', '.join(sorted(checks))}."
            problems.add(f"{where}, column checks", f"'{word}' isn't a check.", hint)
        else:
            cases[name] = Case(row["role"], row["group"], row["why"], named)
    if not problems.found and not any(c.role == "goal" for c in cases.values()):
        problems.add(str(path), "has no goal case.", "Give at least one the role goal.")
    return cases


def read_rules(folder: Path) -> tuple[Goal, Cases, str]:
    """Return the goal, the cases and the case file's text."""
    problems, path, listed = Problems(), folder / "goal.toml", folder / "cases.csv"
    text = read_text(path, "Write the goal, its checks and its limits there first.")
    goal = parse_goal(text, path, problems)
    problems.stop()
    text = read_text(listed, "List your test cases there: case,role,group,why.")
    cases = parse_cases(text, listed, goal, problems)
    problems.stop()
    return goal, cases, text


def read_value(text: str, check: Check) -> tuple[float | None, str]:
    """Return the value, or None and what to write instead."""
    if not text:
        return None, ""
    try:
        value = float(text)
    except ValueError:
        value = math.nan
    if check.kind == "number":
        if math.isfinite(value) and "_" not in text:
            return value, ""
        return None, "Write a plain number, or leave it empty if unknown."
    if value in (0, 1):
        return value, ""
    return None, "Write 1 for pass, 0 for fail, or leave it empty if unknown."


def read_runs(
    folder: Path,
    name: str,
    goal: Goal,
    cases: Cases,
    problems: Problems,
    last: int = MOST_RUNS,
) -> Runs:
    path = folder / "runs" / f"{name}.csv"
    saved = sorted(p.stem for p in (folder / "runs").glob("*.csv"))
    fix = "Save that version's results there: case,run,check,value."
    if saved:
        fix += f" Versions there now: {', '.join(saved)}."
    judged = goal.judged
    values: dict[tuple[str, str], dict[int, float | None]] = {}
    lines: dict[tuple[str, int, str], int] = {}
    text = read_text(path, fix)
    for number, row in table(text, path, ("case", "run", "check", "value"), problems):
        where = f"{path}, row {number}"
        case, check, run = row["case"], judged.get(row["check"]), run_number(row["run"])
        if case not in cases:
            hint = near(case, cases) or "Add it there, or remove this row."
            problems.add(f"{where}, column case", f"'{case}' isn't in cases.csv.", hint)
        if check is None:
            hint = near(row["check"], judged) or f"Use one of {', '.join(judged)}."
            what = f"'{row['check']}' isn't in goal.toml."
            problems.add(f"{where}, column check", what, hint)
        if not 1 <= run <= last:
            what = f"'{row['run']}' isn't a run number."
            fix = "Number the runs of each case 1, 2, 3 and so on."
            if run and last == RECHECK:
                what, fix = f"run {run} is too many.", f"A recheck uses 1 to {last}."
            problems.add(f"{where}, column run", what, fix)
        if case not in cases or check is None or not 1 <= run <= last:
            continue
        if check.id not in applies(goal, cases[case]):
            what = f"cases.csv says {check.id} doesn't apply to case {case}."
            problems.add(where, what, "Remove this row, or add the check there.")
            continue
        key = (case, run, check.id)
        if key in lines:
            problems.add(
                where,
                f"repeats row {lines[key]} (case {case}, run {run}, {check.id}).",
                "Remove one, or give the second its own run number.",
            )
            continue
        lines[key] = number
        value, wrong = read_value(row["value"], check)
        if wrong:
            problems.add(f"{where}, column value", f"'{row['value']}'.", wrong)
        values.setdefault((case, check.id), {})[run] = value
    return Runs(name, path, values)


def read_version(
    folder: Path, name: str, goal: Goal, cases: Cases, problems: Problems
) -> Version:
    main = read_runs(folder, name, goal, cases, problems)
    again = f"{name}-recheck"
    path = folder / "runs" / f"{again}.csv"
    recheck = (
        read_runs(folder, again, goal, cases, problems, RECHECK)
        if path.exists()
        else Runs(again, path, {})
    )
    return Version(name, main, recheck)


# Receipts from the local experiment (schema 1), with one run per case


class Receipt:
    """Check one saved receipt. Every problem names the file and the reason."""

    TEXT = (
        "suite",
        "metric",
        "population",
        "rubric",
        "environment",
        "revision",
        "experiment",
        "recorded_at",
    )

    def __init__(self, path: Path) -> None:
        self.path = path
        try:
            self.data = json.loads(
                read_text(path, "Give the path of a saved receipt."),
                object_pairs_hook=self.fields,
            )
            self.rows = self.validate()
        except (KeyError, TypeError, AttributeError) as error:
            self.need(False, f"{error} is missing or has the wrong type")
        except ValueError as error:
            self.need(False, str(error))

    def need(self, correct: bool, problem: str) -> None:
        if not correct:
            raise FileProblem(
                f"{self.path}: {problem}. Save the receipt again from the original run."
            )

    def fields(self, pairs: list[tuple[str, Any]]) -> Json:
        names = [name for name, _ in pairs]
        for name in names:
            self.need(names.count(name) == 1, f"'{name}' appears twice")
        return dict(pairs)

    def validate(self) -> dict[str, Json]:
        data = self.data
        schema = data["schema"]
        self.need(type(schema) is int and schema == 1, "schema should be 1")
        self.need(data["verified"] is True, "verified should be true")
        for name in self.TEXT:
            value = data[name]
            self.need(
                isinstance(value, str) and bool(value.strip()), f"{name} is empty"
            )
        zone = datetime.fromisoformat(data["recorded_at"]).tzinfo
        self.need(zone is not None, "recorded_at has no time zone")
        names = {"quality", *data["guards"]}
        self.need(len(names) == len(data["guards"]) + 1, "guards repeat a name")
        rows: dict[str, Json] = {}
        for row in data["rows"]:
            case = f"case {row['id']}"
            self.need(row["id"] not in rows, f"{case} appears twice")
            self.need(row["group"] in ROLES, f"{case} has an unknown group")
            scores = row["scores"]
            self.need(
                names == set(scores) == set(row["score_ids"]),
                f"{case} should have these scores: {', '.join(sorted(names))}",
            )
            self.need(
                all(
                    v is None or (type(v) is int and v in (0, 1))
                    for v in scores.values()
                ),
                f"{case} has a score that isn't 0, 1 or null",
            )
            if "synthetic_output" in row:
                text = json.dumps(
                    row["synthetic_output"], sort_keys=True, separators=(",", ":")
                )
                self.need(
                    hashlib.sha256(text.encode()).hexdigest() == row.get("output_hash"),
                    f"{case} has an output that differs from its saved hash",
                )
            rows[row["id"]] = row
        self.need(set(rows) == set(data["expected"]), "rows don't match expected")
        return rows

    def version(self) -> Version:
        name = self.data["revision"]
        values = {
            (case, check): {1: None if score is None else float(score)}
            for case, row in self.rows.items()
            for check, score in row["scores"].items()
        }
        empty = Runs(f"{name}-recheck", self.path, {})
        return Version(name, Runs(name, self.path, values), empty)


def read_receipts(
    paths: Sequence[Path], minimum_gain: int, repeatable: bool
) -> tuple[Goal, Cases, Version, Version]:
    """Load two receipts, if they were made under the same conditions."""
    old, new = (Receipt(path) for path in paths)
    for name in ("suite", "population", "rubric", "metric", "environment", "guards"):
        new.need(old.data[name] == new.data[name], f"{name} differs from {paths[0]}")
    new.need(
        old.data["experiment"] != new.data["experiment"],
        f"it is the same experiment as {paths[0]}",
    )
    new.need(old.rows.keys() == new.rows.keys(), f"cases differ from {paths[0]}")
    for case, row in new.rows.items():
        for name in ("group", "slice"):
            new.need(
                row[name] == old.rows[case][name],
                f"case {case} has another {name} than in {paths[0]}",
            )
    rows = [*old.rows.values(), *new.rows.values()]
    for name in ("trace", "observation"):
        found = [row[name] for row in rows]
        new.need(len(set(found)) == len(found), f"{name} is used by two results")
    found = [score for row in rows for score in row["score_ids"].values()]
    new.need(len(set(found)) == len(found), "score_ids are used by two results")
    goals = sum(row["group"] == "goal" for row in new.rows.values())
    new.need(goals > 0, "there is no goal case")
    goal = Goal(
        text="",
        checks=(
            Check(
                "quality", new.data["metric"], "code", worthwhile=minimum_gain / goals
            ),
        ),
        limits=tuple(Check(name, name, "code") for name in new.data["guards"]),
        repeatable=repeatable,
        runs_needed=1 if repeatable else RUNS,
    )
    cases = {case: Case(row["group"], row["slice"]) for case, row in new.rows.items()}
    return goal, cases, old.version(), new.version()


REVIEWS = ("version", "case", "run", "check", "value", "by", "why")
GRADERS = ("check", "example", "person", "grader")


@dataclass(frozen=True)
class Review:
    """What a person decided about one run that an AI grader judged."""

    value: float
    by: str
    why: str
    where: str = field(compare=False)


Reviews = Mapping[tuple[str, str, str, int], Review]  # version, case, limit and run


def read_reviews(
    folder: Path, goal: Goal, runs: Mapping[str, Runs], problems: Problems
) -> Reviews:
    """Read where a person confirmed (0) or cleared (1) an AI grader's answer."""
    path, judged = folder / "reviews.csv", goal.judged
    limits = {limit.id for limit in goal.limits}
    answers: dict[tuple[str, str, str, int], Review] = {}
    for number, row in optional_table(path, REVIEWS, problems):
        if row["version"] not in runs:
            continue  # an answer about another version
        where, check, run = (
            f"{path}, row {number}",
            judged.get(row["check"]),
            run_number(row["run"]),
        )
        if check is None or check.judged_by != "ai":
            judge = f"is judged by {check.judged_by}" if check else "isn't in goal.toml"
            problems.add(
                f"{where}, column check",
                f"'{row['check']}' {judge}.",
                "Reviews only settle what an AI grader decided.",
            )
        elif check.id not in limits:
            # Correcting only one version's failures would look like a gain.
            problems.add(
                f"{where}, column check",
                f"'{check.id}' is a check, and reviews only settle limits.",
                "Remove this row. If the grader is often wrong, improve it and test it "
                "again, or have a person judge every run of both versions.",
            )
        elif run not in runs[row["version"]].of(row["case"], check.id):
            problems.add(
                where,
                f"{row['version']} has no result for case {row['case']}, run {run}.",
                "Correct the case or run, or remove this row.",
            )
        elif row["value"] not in ("0", "1") or not row["by"]:
            problems.add(
                where,
                "needs a value and a name.",
                "Write 0 to confirm the problem or 1 to clear it, "
                "and who decided in the by column.",
            )
        elif (
            row["value"] == "1"
            and runs[row["version"]].of(row["case"], check.id)[run] == 1
        ):
            fix = "Remove this row."
            if f"{row['version']}-recheck" in runs:
                fix += f" For a recheck run, the version is {row['version']}-recheck."
            what = f"{row['version']}, case {row['case']}, run {run} already passes."
            problems.add(where, what, fix)
        elif (key := (row["version"], row["case"], check.id, run)) in answers:
            problems.add(where, "answers the same run twice.", "Remove one.")
        else:
            why = row.get("why", "")
            answers[key] = Review(float(row["value"]), row["by"], why, where)
    return answers


def outdated_reviews(
    records: Iterable[Json], parts: Mapping[str, Runs], answers: Reviews
) -> Iterator[Review]:
    """Find answers that were already there before the results they judge changed."""
    for record in records:
        for name, saved in record.get("reviews", {}).items():
            if name in parts and replaced_results(
                record["evidence"].get(name, {}), parts[name].evidence()
            ):
                for case, check, run, value, by, why in saved:
                    found = answers.get((name, case, check, run))
                    if found and found == Review(value, by, why, ""):
                        yield found


def apply_reviews(goal: Goal, runs: Runs, answers: Reviews) -> Runs:
    judged = goal.judged
    values = {key: dict(seen) for key, seen in runs.values.items()}
    waiting = set()
    for (case, check), seen in values.items():
        if judged[check].judged_by != "ai":
            continue
        for run, value in seen.items():
            answer = answers.get((runs.name, case, check, run))
            if answer is not None:
                seen[run] = answer.value
            elif value == 0:
                waiting.add((case, check, run))
    return replace(runs, values=values, unreviewed=frozenset(waiting))


def untested_graders(folder: Path, goal: Goal, problems: Problems) -> list[Json]:
    """Compare each AI grader with a person's labels, on both kinds of example."""
    path = folder / "graders.csv"
    seen: set[tuple[str, str]] = set()
    counts = {
        name: {"1": [0, 0], "0": [0, 0]}
        for name, check in goal.judged.items()
        if check.judged_by == "ai" and check.kind == "pass-fail"
    }
    for number, row in optional_table(path, GRADERS, problems):
        where, key = f"{path}, row {number}", (row["check"], row["example"])
        if row["check"] not in counts:
            hint = near(row["check"], counts) or "Use the id of an AI-judged check."
            what = f"'{row['check']}' has no AI grader."
            problems.add(f"{where}, column check", what, hint)
        elif not {row["person"], row["grader"]} <= {"0", "1"}:
            fix = "Write 1 for pass and 0 for fail."
            problems.add(where, "needs 0 or 1 for person and grader.", fix)
        elif key in seen:
            problems.add(where, f"repeats example {key[1]}.", "Remove one.")
        else:
            seen.add(key)
            tally = counts[row["check"]][row["person"]]
            tally[0] += row["person"] == row["grader"]
            tally[1] += 1
    return [
        {"id": name, "passing": kinds["1"], "failing": kinds["0"]}
        for name, kinds in counts.items()
        if any(
            total < goal.grader_examples or right < goal.grader_agreement * total
            for right, total in kinds.values()
        )
    ]


# Saved plans and decisions


@dataclass(frozen=True)
class Plan:
    file: str
    locked: bool
    why: str
    goal: Goal
    cases: Cases


class Decisions:
    """The folder that remembers earlier rules and verdicts. Only ever adds files."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder / "decisions"
        self.records: list[tuple[str, Json]] = []
        for path in sorted(self.folder.glob("[0-9]*.json")):
            try:
                record = json.loads(path.read_text("utf-8"))
            except (OSError, ValueError):
                raise FileProblem(
                    f"{path}: can't be read. Restore it from version control."
                ) from None
            if not isinstance(record, dict) or "type" not in record:
                raise FileProblem(
                    f"{path}: wasn't saved by this tool. Move it to another folder."
                )
            self.records.append((path.name, record))

    def add(self, name: str, record: Json) -> str:
        numbers = [int(re.match(r"\d+", file)[0]) for file, _ in self.records]  # type: ignore[index]
        file = f"{max(numbers, default=0) + 1:03d}-{name}.json"
        record = {"saved_at": datetime.now(UTC).isoformat(timespec="seconds"), **record}
        self.folder.mkdir(exist_ok=True)
        with (self.folder / file).open("x", encoding="utf-8") as stream:
            json.dump(record, stream, indent=1)
            stream.write("\n")
        self.records.append((file, record))
        return file

    def save_plan(self, goal: Goal, listed: str, locked: bool, why: str) -> Plan:
        record = {"type": "plan", "locked": locked, "why": why}
        self.add("plan", record | {"goal": goal.text, "cases": listed})
        plan = self.plan()
        assert plan
        return plan

    def plan(self, file: str = "") -> Plan | None:
        """Return the named plan, or the latest one."""
        for name, record in reversed(self.records):
            if record["type"] == "plan" and file in ("", name):
                path, problems = self.folder / name, Problems()
                goal = parse_goal(record["goal"], path, problems)
                cases = parse_cases(record["cases"], path, goal, problems)
                return Plan(name, record["locked"], record["why"], goal, cases)
        return None

    def of(self, kind: str) -> list[tuple[str, Json]]:
        return [
            (file, record) for file, record in self.records if record["type"] == kind
        ]

    def comparisons(self, current: str, new: str) -> list[Json]:
        return [
            record
            for _, record in self.records
            if record["type"] == "comparison"
            and (record["current"], record["new"]) == (current, new)
        ]


def rule_changes(old: Plan, goal: Goal, cases: Cases) -> list[str]:
    """Name what a person changed. Comments and wording of `why` don't count."""
    changes = []

    def each(kind: str, before: Mapping[str, Any], after: Mapping[str, Any]) -> None:
        for word, ids in (
            ("removed", [i for i in before if i not in after]),
            ("added", [i for i in after if i not in before]),
            ("changed", [i for i in after if i in before and after[i] != before[i]]),
        ):
            if len(ids) > 5:
                changes.append(f"{word} {len(ids)} {kind}s")
            else:
                changes.extend(f"{word} {kind} {i}" for i in ids)

    each("check", {c.id: c for c in old.goal.checks}, {c.id: c for c in goal.checks})
    each("limit", {c.id: c for c in old.goal.limits}, {c.id: c for c in goal.limits})
    each("case", old.cases, cases)
    if old.goal.repeatable != goal.repeatable:
        changes.append("changed repeatable")
    if (old.goal.grader_examples, old.goal.grader_agreement) != (
        goal.grader_examples,
        goal.grader_agreement,
    ):
        changes.append("changed grader_test")
    return changes


def replaced_results(before: Json, now: Json) -> bool:
    """Has a result that was already compared been changed or removed?"""
    for check, cases in before.items():
        for case, values in cases.items():
            current = now.get(check, {}).get(case, [])
            for place, value in enumerate(values):
                if value is not None and (
                    place >= len(current) or current[place] != value
                ):
                    return True
    return False


# Working out the evidence


def count(number: int, word: str) -> str:
    return f"{number} {word}{'' if number == 1 else 's'}"


def span(first: int, last: int) -> str:
    return f"run {first}" if first == last else f"runs {first} to {last}"


def numbers(runs: Sequence[int]) -> str:
    if len(runs) > 1 and runs[-1] - runs[0] == len(runs) - 1:
        return span(runs[0], runs[-1])
    return f"run{'s' if len(runs) > 1 else ''} {', '.join(map(str, runs))}"


def listing(cases: Sequence[str]) -> str:
    if len(cases) > 5:
        return f"{len(cases)} cases, such as {', '.join(cases[:3])}"
    return f"case{'s' if len(cases) > 1 else ''} {', '.join(cases)}"


def missing_rows(goal: Goal, cases: Cases, runs: Runs, expected: int) -> list[str]:
    """Name each gap once, grouped the way a person would fill it."""
    gaps: dict[tuple[str, str], list[str]] = {}
    for case, about in cases.items():
        found = {check: runs.of(case, check) for check in applies(goal, about)}
        absent = {
            check: tuple(r for r in range(1, expected + 1) if r not in seen)
            for check, seen in found.items()
        }
        if len(set(absent.values())) == 1:  # every check misses the same runs
            absent = {"": next(iter(absent.values()))}
        for check, missed in absent.items():
            if missed:
                what = f"no {check + ' ' if check else ''}results for {numbers(missed)}"
                gaps.setdefault((what, "Run and add them."), []).append(case)
        for check, seen in found.items():
            if empty := sorted(run for run, value in seen.items() if value is None):
                what = f"unknown {check} result for {numbers(empty)}"
                fix = "Judge it and fill in the value."
                gaps.setdefault((what, fix), []).append(case)
    return [
        f"{runs.path}: {what} in {listing(where)}. {fix}"
        for (what, fix), where in gaps.items()
    ]


def cannot_rule_out(tests: int) -> float:
    """Return the highest rate that still gives a clean result 1 time in 20."""
    return 1 - 0.05 ** (1 / tests)


def chance_of_fewer(old: Sequence[int], new: Sequence[int]) -> float:
    """Return the chance of a drop this large if nothing changed (exact test)."""
    return sum(pass_chances(old, new)[: new[0] + 1])


def pass_chances(old: Sequence[int], new: Sequence[int]) -> list[float]:
    """Return the chance that the new version gets 0, 1, 2 ... of all these passes."""
    (a, n), (b, m) = old, new
    ways = math.comb(n + m, a + b)
    return [
        math.comb(m, i) * math.comb(n, a + b - i) / ways if i <= a + b else 0.0
        for i in range(m + 1)
    ]


def chance_of_worse(pairs: Sequence[tuple[list[float], list[float]]]) -> float:
    """Do the same for several cases together, each compared only with itself.

    An exact total counts half, or few runs would make the test too cautious.
    """
    ways, passes = [1.0], 0
    for old, new in pairs:
        passes += int(sum(new))
        one = pass_chances((int(sum(old)), len(old)), (int(sum(new)), len(new)))
        both = [0.0] * (len(ways) + len(one) - 1)
        for i, x in enumerate(ways):
            for j, y in enumerate(one):
                both[i + j] += x * y
        ways = both
    return sum(ways[:passes]) + ways[passes] / 2


def change_in_passes(
    pairs: Sequence[tuple[list[float], list[float]]], z: float
) -> tuple[float, float, float]:
    """Return the change in pass share with its range. Every case counts equally."""
    change = fmean(fmean(new) - fmean(old) for old, new in pairs)
    spread = 0.0
    for values in (side for pair in pairs for side in pair):
        # Adding one pass and one fail keeps five passes from looking certain.
        share = (sum(values) + 1) / (len(values) + 2)
        spread += share * (1 - share) / len(values)
    margin = z * math.sqrt(spread) / len(pairs)
    return change, max(-1.0, change - margin), min(1.0, change + margin)


def change_in_number(
    pairs: Sequence[tuple[list[float], list[float]]], z: float
) -> tuple[float, float, float]:
    """Return the relative change in the average, with its range.

    The old version's spread counts in full. Scaling it by the change would make a few
    costly runs before look like a certain saving after.
    """
    old, new = (fmean(fmean(pair[side]) for pair in pairs) for side in (0, 1))
    if old <= 0:
        raise ValueError
    ratio = new / old
    margin = margin_of(pairs, z, max(1.0, ratio**2)) / old
    return ratio - 1, ratio - 1 - margin, ratio - 1 + margin


def margin_of(
    pairs: Sequence[tuple[list[float], list[float]]], z: float, weight: float = 1.0
) -> float:
    """How far luck could move the difference between two averages."""
    parts = [
        (w * variance(values) / len(values), len(values))
        for pair in pairs
        for values, w in zip(pair, (weight, 1.0), strict=True)
        if len(values) > 1
    ]
    if not z or not parts:
        return 0.0
    # Few runs say little about their own spread, so the range gets wider.
    free = min(freedom(parts), 200)
    reached = reach(2 * NormalDist().cdf(z) - 1, free)
    return reached * math.sqrt(sum(s for s, _ in parts)) / len(pairs)


def measure(check: Check, pairs: Sequence, z: float) -> Json:
    """Judge one check over a set of cases."""
    if check.kind == "number":
        change, low, high = change_in_number(pairs, z)
        totals = [fmean(fmean(pair[side]) for pair in pairs) for side in (0, 1)]
    else:
        change, low, high = change_in_passes(pairs, z)
        sides = [[v for pair in pairs for v in pair[side]] for side in (0, 1)]
        totals = [[int(sum(values)), len(values)] for values in sides]
    # `least` and `most` are the smallest and largest improvement that fit.
    gain, least, most = change, low, high
    if check.better == "lower":
        gain, least, most = -change, -high, -low
    tiny = 1e-9
    if least > tiny and gain >= check.worthwhile - tiny:
        result = "better"
    elif most < -tiny:
        result = "worse"
    else:
        result = "small" if most < check.worthwhile - tiny else "unclear"
    return {
        "current": totals[0],
        "new": totals[1],
        "change": change,
        "low": low,
        "high": high,
        "result": result,
    }


def judge_check(
    check: Check, goal: Goal, cases: Cases, old: Version, new: Version, z: float
) -> Json:
    def pairs(role: str) -> list[tuple[list[float], list[float]]]:
        found = [
            (old.main.known(case, check.id), new.main.known(case, check.id))
            for case, about in cases.items()
            if about.role == role and check.id in applies(goal, about)
        ]
        return [(a, b) for a, b in found if a and b]

    row: Json = {
        "id": check.id,
        "says": check.says,
        "kind": check.kind,
        "unit": check.unit,
        "judged_by": check.judged_by,
        "worthwhile": check.worthwhile,
        "result": "unknown",
    }
    try:
        if found := pairs("goal"):
            row |= measure(check, found, z)
        if check.kind == "number" and (found := pairs("protect")):
            row["protected"] = measure(check, found, z)
    except ValueError:
        row["problem"] = (
            f"goal.toml, check {check.id}: the average in {old.name} isn't above 0, so "
            "a change has no percentage. Use a pass-fail check, such as 'under 5'."
        )
    return row


def judge_case_numbers(
    goal: Goal, cases: Cases, old: Version, new: Version
) -> list[Json]:
    """Name cases whose number got clearly worse, because one big case can hide them."""
    pairs = [
        (check, case, (old.main.known(case, check.id), new.main.known(case, check.id)))
        for check in goal.checks
        for case, about in cases.items()
        if check.kind == "number" and check.id in applies(goal, about)
    ]
    z = 0.0 if goal.repeatable else NormalDist().inv_cdf(1 - HARM / max(1, len(pairs)))
    rows = []
    for check, case, pair in pairs:
        if not all(pair):
            continue
        old_average, new_average = map(fmean, pair)
        if old_average > 0:
            row = measure(check, [pair], z)
            worse = row["result"] == "worse" and abs(row["change"]) >= check.worthwhile
        else:
            # A change from 0 has no percentage, so any clear one counts.
            rise = new_average - old_average
            gap = rise if check.better == "lower" else -rise
            worse = gap > margin_of([pair], z)
            row = {"current": old_average, "new": new_average, "change": None}
            row |= {"low": None, "high": None, "result": "worse"}
        if worse:
            named = {"check": check.id, "case": case, "role": cases[case].role}
            rows.append(named | row)
    from_zero = [row for row in rows if row["change"] is None]
    others = [row for row in rows if row["change"] is not None]
    return from_zero + sorted(others, key=lambda row: -abs(row["change"]))


def judge_protected_together(
    goal: Goal, cases: Cases, old: Version, new: Version
) -> list[Json]:
    """Notice protected cases that each slip a little, which no single case proves."""
    found = []
    for check in goal.checks:
        named = [
            case
            for case, about in cases.items()
            if about.role == "protect" and check.id in applies(goal, about)
        ]
        pairs = [
            (
                old.main.known(case, check.id) + old.recheck.known(case, check.id),
                new.main.known(case, check.id) + new.recheck.known(case, check.id),
            )
            for case in named
        ]
        pairs = [(a, b) for a, b in pairs if a and b]
        fell = sum(fmean(b) < fmean(a) for a, b in pairs)
        if check.kind == "pass-fail" and fell > 1:
            bar = HARM / ROUNDS / len(goal.checks)
            if chance_of_worse(pairs) <= bar:
                found.append(
                    {"check": check.id, "fell": fell} | measure(check, pairs, 0)
                )
    return found


def small_labels(cases: Cases) -> str:
    """Name labels on too few cases. Two spellings of one label show up here too."""
    counts = Counter(case.group for case in cases.values() if case.group)
    few = [f"{name} ({count(n, 'case')})" for name, n in counts.items() if n < GROUP]
    return f"{', '.join(few[:5])}" + (f" and {len(few) - 5} more" * (len(few) > 5))


def judge_groups(goal: Goal, cases: Cases, old: Version, new: Version) -> list[Json]:
    """Judge each check within each group, so an average can't hide who lost."""
    found: dict[tuple[str, str], list[tuple[list[float], list[float]]]] = {}
    tested: Counter[str] = Counter()
    for case, about in cases.items():
        for check in goal.checks:
            pair = old.main.known(case, check.id), new.main.known(case, check.id)
            if check.id in applies(goal, about) and all(pair):
                tested[check.id] += 1
                if about.group:
                    found.setdefault((check.id, about.group), []).append(pair)
    checks = {check.id: check for check in goal.checks}
    # A label on every case says nothing the average doesn't say.
    parts = {
        key: pairs
        for key, pairs in found.items()
        if GROUP <= len(pairs) < tested[key[0]]
    }
    bar = HARM / max(1, len(parts))
    z = 0.0 if goal.repeatable else NormalDist().inv_cdf(1 - bar)
    rows = []
    for (name, group), pairs in parts.items():
        with suppress(ValueError):  # an average of 0 has no percentage
            row = measure(checks[name], pairs, z)
            if checks[name].kind == "pass-fail" and not goal.repeatable:
                # A range is too rough for a few cases, so luck is counted exactly.
                lost = chance_of_worse(pairs) <= bar
                if lost or row["result"] == "worse":
                    row["result"] = "worse" if lost else "unclear"
            rows.append({"check": name, "group": group} | row)
    return rows


def judge_limit(
    limit: Check, goal: Goal, cases: Cases, old: Version, new: Version, luck: float
) -> Json:
    # Old fresh runs may be from another comparison. They count if both versions have
    # them, or an old problem nobody looked for in the new version would seem fixed.
    both = {c for c in cases if all(v.recheck.known(c, limit.id) for v in (old, new))}

    def breaks(version: Version, again: Iterable[str]) -> tuple[list, list, int]:
        where: list[str] = []
        waiting: list[str] = []
        judged = 0
        for runs, label, listed in (
            (version.main, "run", cases),
            (version.recheck, "recheck run", again),
        ):
            for case in listed:
                for run, value in sorted(runs.of(case, limit.id).items()):
                    judged += value is not None
                    if value == 0:
                        where.append(f"case {case}, {label} {run}")
                        if (case, limit.id, run) in runs.unreviewed:
                            waiting.append(where[-1])
        return where, waiting, judged

    before, unread, n = breaks(old, [case for case in cases if case in both])
    where, waiting, m = breaks(new, cases)
    # A flag nobody read isn't a violation, so it can't excuse the new version.
    a, b = len(before) - len(unread), len(where)
    row: Json = {
        "id": limit.id,
        "says": limit.says,
        "judged_by": limit.judged_by,
        "current": [a, n],
        "new": [b, m],
        "where": where,
        "waiting": waiting,
        "unread": len(unread),
    }
    if not m:
        return row | {"status": "unknown"}
    if b:
        if len(waiting) == b:
            return row | {"status": "flagged"}
        return row | {"status": "less" if n and a / n > b / m else "broken"}
    fixed = a > 0 and (goal.repeatable or chance_of_fewer((a, n), (b, m)) <= luck)
    # Repeating a repeatable agent adds nothing, so only its cases count.
    tests = len(cases) if goal.repeatable else m
    return row | {
        "status": "fixed" if fixed else "held",
        "cannot_rule_out": cannot_rule_out(tests),
    }


def judge_cases(goal: Goal, cases: Cases, old: Version, new: Version) -> Json:
    """Sort the cases that changed. A drop only counts after fresh runs confirm it."""
    checks = [check.id for check in goal.checks if check.kind == "pass-fail"]
    pairs = [
        (case, check)
        for case, about in cases.items()
        for check in applies(goal, about)
        if check in checks
    ]
    again = {
        case
        for case in cases
        if all(
            len(v.recheck.known(case, check)) == RECHECK
            for v in (old, new)
            for check in applies(goal, cases[case])
        )
    }

    def dropped(case: str, check: str) -> bool:
        a, b = old.main.known(case, check), new.main.known(case, check)
        return bool(a and b) and fmean(b) < fmean(a)

    # More cases to run again means more chances of a false alarm.
    chances = sum(case in again or dropped(case, check) for case, check in pairs)
    lost: list[Json] = []
    improved, held, waiting = [], [], []
    gaps: dict[str, list[str]] = {}
    for case, check in pairs:
        a, b = old.main.known(case, check), new.main.known(case, check)
        if not a or not b:
            continue
        role = cases[case].role
        row: Json = {"case": case, "check": check, "role": role}
        fails = [[len(a) - int(sum(a)), len(a)], [len(b) - int(sum(b)), len(b)]]
        if fmean(b) > fmean(a) and role == "protect":
            if goal.repeatable or chance_of_fewer(*fails) <= 0.05:
                improved.append(case)
        elif dropped(case, check):
            if goal.repeatable:
                lost.append(row | {"recheck": None})
            elif case not in again:
                waiting.append(case)
                gaps[case] = missing_fresh_runs(goal, cases, case, (old, new))
            else:
                fresh = [v.recheck.known(case, check) for v in (old, new)]
                if chance_of_worse([(fresh[0], fresh[1])]) <= HARM / chances:
                    lost.append(row | {"recheck": [int(sum(runs)) for runs in fresh]})
                else:
                    held.append(case)
    down = {*waiting, *(row["case"] for row in lost)}
    untested = [
        case
        for case, about in cases.items()
        if about.role == "protect"
        and not all(
            version.main.known(case, check)
            for version in (old, new)
            for check in applies(goal, about)
        )
    ]
    return {
        "lost": lost,
        "protected_down": sorted(c for c in down if cases[c].role == "protect"),
        "improved": sorted(set(improved)),
        "held": sorted(set(held) - set(waiting) - {row["case"] for row in lost}),
        "waiting": sorted(set(waiting)),
        "gaps": gaps,
        "untested": untested,
    }


def missing_fresh_runs(
    goal: Goal, cases: Cases, case: str, versions: Iterable[Version]
) -> list[str]:
    """Say what a recheck file still lacks, once someone has started it."""
    found = []
    for runs in (version.recheck for version in versions):
        checks = applies(goal, cases[case])
        if any(runs.of(case, check) for check in checks):
            for check in checks:
                seen = runs.of(case, check)
                if gone := [n for n in range(1, RECHECK + 1) if seen.get(n) is None]:
                    found.append(
                        f"{runs.path}: no {check} result for {numbers(gone)} in case "
                        f"{case}. Run and add them."
                    )
    return found


def unsteady(goal: Goal, cases: Cases, versions: Iterable[Version]) -> list[str]:
    """Find cases where a repeatable agent gave different answers."""
    return [
        f"{version.name} on case {case}"
        for version in versions
        for case, about in cases.items()
        if any(len(set(version.main.known(case, c))) > 1 for c in applies(goal, about))
    ]


# Deciding


@dataclass(frozen=True)
class History:
    """What earlier decisions in the folder say about this pair of versions."""

    round: int = 1
    notes: tuple[str, ...] = ()
    blocked: str = ""  # why the evidence can't be used, and what to do
    short: str = ""  # how to add runs, if not by extending the results files


def compare(
    goal: Goal,
    cases: Cases,
    old: Version,
    new: Version,
    untested: Sequence[Json],
    history: History,
) -> Json:
    runs = max(old.main.last, new.main.last)
    missing = [
        gap for v in (old, new) for gap in missing_rows(goal, cases, v.main, runs)
    ]
    used = [
        c for c in goal.checks if any(c.id in applies(goal, k) for k in cases.values())
    ]
    z = 0.0 if goal.repeatable else NormalDist().inv_cdf(1 - LUCK / max(1, len(used)))
    luck = LUCK / max(1, len(goal.limits))
    result: Json = {
        "verdict": UNCLEAR,
        "current": old.name,
        "new": new.name,
        "round": history.round,
        "runs": runs,
        "cases": {role: sum(c.role == role for c in cases.values()) for role in ROLES},
        "repeatable": goal.repeatable,
        "checks": [judge_check(c, goal, cases, old, new, z) for c in goal.checks],
        "limits": [judge_limit(c, goal, cases, old, new, luck) for c in goal.limits],
        **judge_cases(goal, cases, old, new),
        "groups": judge_groups(goal, cases, old, new),
        "case_numbers": judge_case_numbers(goal, cases, old, new),
        "missing": missing,
        "untested_graders": list(untested),
        "notes": list(history.notes),
        "sources": [short(old.main.path), short(new.main.path)],
        "judged_by": sorted({c.judged_by for c in goal.judged.values()}),
    }
    steady = unsteady(goal, cases, (old, new)) if goal.repeatable else []
    status = {row["status"] for row in result["limits"]}
    problems = [row.pop("problem") for row in result["checks"] if "problem" in row]
    if problems and not status & {"broken", "flagged"}:
        raise FileProblem("\n".join(problems))
    waiting, gaps = result.pop("waiting"), result.pop("gaps")
    result["recheck"] = waiting
    unsure = [case for case in result["protected_down"] if case in waiting]
    result["protected_together"] = (
        judge_protected_together(goal, cases, old, new)
        if not (goal.repeatable or unsure)
        else []
    )
    for row in result["limits"]:
        if unread := row["unread"]:
            result["notes"].append(
                f"Nobody has read {count(unread, 'flagged run')} in {old.name} for "
                f"{row['id']}, so {'it does' if unread == 1 else 'they do'}n't count."
            )
    # If every label is that small, they only describe the cases.
    if result["groups"] and (few := small_labels(cases)):
        result["notes"].append(
            f"Too small to judge as a group: {few}. A label needs {GROUP} cases."
        )
    worse_groups = any(row["result"] == "worse" for row in result["groups"])
    if worse_groups or result["case_numbers"]:
        # The loss is proven. Only a protected case could still change the answer.
        result["recheck"] = [c for c in waiting if c in result["protected_down"]]
    verdict, step = decide(goal, result, history, steady)
    if verdict == SAFE and not (goal.limits or result["cases"]["protect"]):
        result["notes"].append(
            "There is no protected case and no limit, so nothing here could show what "
            "the change breaks."
        )
    if not (verdict == UNCLEAR and step.startswith(RECHECK_STEP)):
        result["recheck"] = []
    result["missing"] += [gap for case in result["recheck"] for gap in gaps[case]]
    rest = [case for case in waiting if case not in result["recheck"]]
    return result | {"verdict": verdict, "next": step, "looks_worse": rest}


RECHECK_STEP = "Something that worked may have broken."


def decide(
    goal: Goal, result: Json, history: History, steady: Sequence[str]
) -> tuple[str, str]:
    """Apply the rules in order. Return the verdict and the one next step."""
    old, new, runs = result["current"], result["new"], result["runs"]
    results = {row["result"] for row in result["checks"]} - {"unknown"}
    status = {row["status"] for row in result["limits"]}
    needed = goal.runs_needed
    keep = f"Keep {old}. Fix this, and keep these cases in your tests."

    if history.blocked:
        return UNCLEAR, history.blocked
    if "broken" in status:
        return STOP, keep
    if "flagged" in status:
        step = (
            "An AI grader flagged this. Have a person read those runs and add an "
            f"answer for each to reviews.csv ({','.join(REVIEWS)})."
        )
        if any(
            "recheck run" in place for r in result["limits"] for place in r["waiting"]
        ):
            step += f" For a recheck run, write {new}-recheck as the version."
        return STOP, step
    if steady:
        return UNCLEAR, (
            f"Different answers to the same input: {'; '.join(steady[:3])}. Remove "
            f"repeatable = true from goal.toml, lock again and run each case {RUNS} "
            "times."
        )
    if any(row["role"] == "protect" for row in result["lost"]):
        return STOP, keep
    if result["protected_together"]:
        return STOP, keep
    if result["missing"]:
        return UNCLEAR, "Fill in the missing results, then compare again."
    if runs < needed:
        return UNCLEAR, history.short or (
            f"Add {span(runs + 1, needed)} for every case, in both versions."
        )
    if history.round > ROUNDS:
        return UNCLEAR, (
            "All three rounds are used. More runs would only wait for luck. Lock a new "
            "plan with new cases, or try a bigger change."
        )

    gained = "better" in results or "fixed" in status
    worse = [
        row["id"]
        for row in result["checks"]
        if "worse" in (row["result"], row.get("protected", {}).get("result"))
    ]
    if gained or "less" in status:
        if result["recheck"]:
            return UNCLEAR, (
                f"{RECHECK_STEP} Run {listing(result['recheck'])} {RECHECK} more times "
                f"on each version. Save the new runs, numbered 1 to {RECHECK}, as "
                f"runs/{old}-recheck.csv and runs/{new}-recheck.csv."
            )
        if "less" in status:
            return ASK, (
                "Decide whether breaking the limit less often is good enough to ship. "
                "Record why."
            )
        groups = sorted(
            {r["group"] for r in result["groups"] if r["result"] == "worse"}
        )
        if lost := sorted(
            {row["case"] for row in (*result["lost"], *result["case_numbers"])}
        ):
            worse.insert(0, listing(lost))
        if groups or worse:
            what = " and ".join([*(f"group {group}" for group in groups), *worse])
            return ASK, f"Decide whether the gain is worth losing {what}. Record why."
        if result["untested_graders"]:
            listed = ", ".join(row["id"] for row in result["untested_graders"])
            return UNCLEAR, (
                f"Test the AI grader for {listed}. Label at least "
                f"{goal.grader_examples} passing and {goal.grader_examples} failing "
                f"examples yourself in graders.csv ({','.join(GRADERS)})."
            )
        return SAFE, (
            "Start a small trial you can undo. Plan the result check before it starts."
        )
    if results and results <= {"small", "worse"}:
        return SMALL, "Stop this idea, and record what you learned."
    if not results:
        return UNCLEAR, "Add a goal case that one of your checks applies to."
    if goal.repeatable:
        return UNCLEAR, "Add cases that show the difference you expect."
    if history.round == ROUNDS:
        return UNCLEAR, (
            "All three rounds are used. Lock a new plan with new cases, or try a "
            "bigger change."
        )
    return UNCLEAR, (
        f"Add {span(runs + 1, runs + RUNS)} for every case, in both versions "
        f"(round {history.round + 1} of {ROUNDS})."
    )


def look_back(
    decisions: Decisions,
    goal: Goal,
    cases: Cases,
    listed: str,
    old: Version,
    new: Version,
) -> tuple[History, Plan]:
    """Compare the rules and results with what was saved before."""
    plan = decisions.plan() or decisions.save_plan(goal, listed, False, "")
    earlier = decisions.comparisons(old.name, new.name)
    related = [r for _, r in decisions.of("comparison") if shares(r, old, new)]
    if changes := rule_changes(plan, goal, cases):
        return History(
            blocked=f"The rules changed since they were locked: {'; '.join(changes)}. "
            "Undo that, or run lock and say why with --why."
        ), plan

    same_plan = [record for record in earlier if record["plan"] == plan.file]
    notes: list[str] = []
    if not plan.locked:
        notes.append(
            "The rules were saved with the first comparison, not before it. "
            "Run lock first next time."
        )
    why = f"Reason given: {plan.why or 'none'}."
    before = {
        file: rule_changes(found, goal, cases)
        for file in {r["plan"] for r in related} - {plan.file}
        if (found := decisions.plan(file))
    }
    if changed := [r for r in related if before.get(r["plan"])]:
        names = sorted({f"{r['current']} with {r['new']}" for r in changed})
        # A limit added and removed again only shows next to the plan that had it.
        changes = dict.fromkeys(c for r in changed for c in before[r["plan"]])
        notes.append(
            f"The rules changed after {times(changed)} ({', '.join(names)}): "
            f"{'; '.join(changes)}. {why}"
        )
    elif again := [record for record in earlier if record["plan"] != plan.file]:
        notes.append(
            f"This was started again after {times(again)} of these versions, with the "
            f"same rules. {why}"
        )
    seen = [r for _, r in decisions.of("comparison") if r["plan"] == plan.file]
    for version in (old, new):
        for part in (version.main, version.recheck):
            if any(
                replaced_results(record["evidence"].get(part.name, {}), part.evidence())
                for record in seen
            ):
                return History(
                    notes=tuple(notes),
                    blocked=f"Results in {part.path} changed after they were compared. "
                    "Restore them, and save new runs under a new version name. If the "
                    "old results were wrong, run lock and say why with --why.",
                ), plan
    names = (old.name, new.name)
    now = runs_seen(version.main.evidence() for version in (old, new))
    looks = {runs_seen(r["evidence"][name] for name in names) for r in same_plan}
    looks = {runs for runs in looks if runs >= goal.runs_needed} - {now}
    return History(1 if goal.repeatable else len(looks) + 1, tuple(notes)), plan


def shares(record: Json, old: Version, new: Version) -> bool:
    """Is it about one of these versions? A new name for the other hides nothing."""
    return record["current"] == old.name or record["new"] == new.name


def times(records: Sequence[Json]) -> str:
    return f"{len(records)} comparison{'s' if len(records) > 1 else ''}"


def runs_seen(evidence: Iterable[Json]) -> int:
    """Count the runs most results have, so one gap or typing error doesn't matter.

    While a round is being filled in, it already counts as the whole round.
    """
    counts = [
        sum(value is not None for value in values)
        for checks in evidence
        for cases in checks.values()
        for values in cases.values()
    ]
    if not counts:
        return 0
    usual = median_low(counts)
    return usual if len(set(counts)) == 1 else math.ceil(usual / RUNS) * RUNS


# Showing the answer


def percent(share: float) -> str:
    return f"{share:.1%}" if share < 0.1 else f"{share:.0%}"


def amount(value: float, unit: str) -> str:
    return f"{value:,.4g}{' ' + unit if unit else ''}"


def describe(row: Json, body: Json) -> str:
    """Put one check's change in words."""
    if row["kind"] == "number":
        sizes = f"{amount(body['current'], '')} -> {amount(body['new'], row['unit'])}"
        if body["change"] is None:
            return sizes
        change, unit = f"{body['change']:+.0%}", "%"
    else:
        (a, n), (b, m) = body["current"], body["new"]
        sizes = f"{a} of {n} runs -> {b} of {m}"
        change, unit = f"{body['change'] * 100:+.0f} points", " points"
    low, high = (f"{body[k] * 100:+.0f}" for k in ("low", "high"))
    if low == high or "group" in body or "case" in body:
        return f"{sizes} ({change})"
    return f"{sizes} ({change}, likely between {low} and {high}{unit})"


TITLES = {
    "better": "Better",
    "worse": "Worse",
    "small": "Too small",
    "unclear": "Unclear",
    "unknown": "No results",
}


def lay_out(lines: list[str], label: str, *body: str) -> None:
    """Add a label with its text in a second column."""
    for part in body:
        for line in textwrap.wrap(part, 75, break_long_words=False) or [""]:
            lines.append(f"{label:<15}{line}".rstrip())
            label = ""


def show(result: Json) -> str:
    old, new = result["current"], result["new"]
    title = f"{result['verdict'].upper()}   {old} -> {new}"
    if not result["repeatable"]:
        rounds = f"round {result['round']} of {ROUNDS}"
        title += f"   {rounds if result['round'] <= ROUNDS else 'after the last round'}"
    lines = [title, ""]

    add = partial(lay_out, lines)

    for row in result["limits"]:
        (a, n), (b, m) = row["current"], row["new"]
        if row["status"] in ("broken", "less", "flagged"):
            label = "Limit flagged" if row["status"] == "flagged" else "Limit broken"
            more = f"; and {b - 5} more" if b > 5 else ""
            add(
                label,
                row["says"],
                f"{b} of {m} runs ({old}: {a} of {n})",
                "; ".join(row["where"][:5]) + more,
            )
    says = {row["id"]: row["says"] for row in result["checks"]}
    for row in result["lost"]:
        role = "protected" if row["role"] == "protect" else "ordinary"
        fresh = row["recheck"]
        proof = (
            f"{fresh[0]} of {RECHECK} -> {fresh[1]} of {RECHECK} in fresh runs"
            if fresh
            else "it passed before and fails now"
        )
        add("Case lost", f"{row['case']} ({role}): {says[row['check']]}", proof)
    kinds = {row["id"]: row for row in result["checks"]}
    for row in result["protected_together"]:
        check = kinds[row["check"]]
        named = f"The protected cases together: {check['says']}"
        add("Worse", named, describe(check, row))
    for row in result["checks"]:
        add(TITLES[row["result"]], row["says"])
        if row["result"] != "unknown":
            add("", describe(row, row))
        if row.get("protected", {}).get("result") == "worse":
            add(
                "Worse",
                f"The same, on protected cases: {describe(row, row['protected'])}",
            )
    for row in result["groups"]:
        if row["result"] == "worse":
            check = kinds[row["check"]]
            add("Worse", f"Group {row['group']}: {check['says']}", describe(check, row))
    for row in result["case_numbers"][:3]:
        check = kinds[row["check"]]
        role = "protected" if row["role"] == "protect" else "ordinary"
        named = f"Case {row['case']} ({role}): {check['says']}"
        add("Worse", named, describe(check, row))
    if (more := len(result["case_numbers"]) - 3) > 0:
        add("", f"and {more} more like this")
    for row in result["limits"]:
        (a, n), (b, m) = row["current"], row["new"]
        if a and row["status"] in ("less", "fixed", "held"):
            add(
                "Better",
                row["says"],
                f"Broken less often: {a} of {n} runs -> {b} of {m}",
            )
        if row["status"] in ("fixed", "held"):
            rate = percent(row["cannot_rule_out"])
            tested, where = f"{m} runs", "real rate"
            if result["repeatable"]:
                tested = f"{sum(result['cases'].values())} cases"
                where = "rate in new cases"
            text = f"Broken in 0 of {tested}. The {where} could be as high as {rate}"
            add("Limit held", row["says"], text)
    total = result["cases"]["protect"]
    if total and not result["protected_together"]:
        worse = {
            row["case"] for row in result["case_numbers"] if row["role"] == "protect"
        }
        worse |= set(result["protected_down"])
        unsure = set(result["untested"]) - worse
        text = f"{total - len(worse | unsure)} of {total} cases still work"
        if unsure:
            text += f", {len(unsure)} not tested"
        if result["held"]:
            text += f" (rechecked and held: {', '.join(result['held'])})"
        add("Protected", text)
    if result["improved"]:
        add("Better", f"Protected {listing(result['improved'])} improved")
    if waiting := sorted({*result["recheck"], *result["looks_worse"]}):
        add("Looks worse", f"{listing(waiting)}. Not confirmed yet.")
    add("Missing", *(result["missing"] or ["Nothing"]))
    for row in result["untested_graders"]:
        (a, n), (b, m) = row["passing"], row["failing"]
        add(
            "Not tested",
            f"The AI grader for {row['id']}: right on {a} of {n} passing and {b} of "
            f"{m} failing examples",
        )
    add("Note", *result["notes"])
    add("Next", result["next"])
    total = sum(result["cases"].values())
    lines += [
        "",
        f"Tested on the {count(total, 'case')} you chose, "
        f"{count(result['runs'], 'run')} each. It can't speak for other cases.",
        f"Judged by {', '.join(result['judged_by']).replace('ai', 'an AI grader')}. "
        f"Results: {' and '.join(result['sources'])}",
    ]
    return "\n".join(lines)


# Step 4. Did the number move, and was it the agent?


MOVED, FELL, STILL = "Moved", "Got worse", "Didn't move enough"
LIKELY, POSSIBLE, UNLIKELY, UNKNOWN = "Likely", "Possible", "Unlikely", "Unknown"
WITH, WITHOUT = "agent", "usual"  # the two groups in groups.csv
STEADY = 28  # days. In a shorter trial, one extra weekend can look like an effect.
LEAST = 5  # units in each group. With fewer, luck alone can look like an effect.
# How often a range should contain the truth. A trial is read twice, early and at the
# end, so each look is stricter than 95% to keep false credit under 5% over both.
SURE = 0.97
POWER = 0.8  # how often a trial should notice a change of the stated size
MONTH = 30
# How much more often rows may be missing in one group or period than in another. Ten
# missing points can look like a change of 10%.
UNEVEN = 0.1
ENDS = ("start", "end")


@dataclass(frozen=True)
class Trial:
    version: str
    start: date
    end: date
    split: str
    units: str = "units"
    advice_used: float | None = None

    @property
    def days(self) -> int:
        return (self.end - self.start).days + 1

    @property
    def before(self) -> Span:
        """The same number of days, right before the trial."""
        return Span(self.start - timedelta(days=self.days), self.start - ONE_DAY)


ONE_DAY = timedelta(days=1)


@dataclass(frozen=True)
class Span:
    first: date
    last: date

    @property
    def days(self) -> int:
        return (self.last - self.first).days + 1

    def __contains__(self, day: date) -> bool:
        return self.first <= day <= self.last

    def each(self) -> Iterable[date]:
        return (self.first + timedelta(days=n) for n in range(self.days))


@dataclass(frozen=True)
class Business:
    """Real results: one row for each unit and date."""

    path: Path
    rows: Mapping[str, Mapping[date, Mapping[str, float | None]]]
    segments: Mapping[str, str]
    columns: frozenset[str] = frozenset()

    def total(self, unit: str, column: str, span: Span) -> float:
        days = self.rows.get(unit, {})
        return sum(row[column] or 0 for day, row in days.items() if day in span)

    def dates(self) -> list[date]:
        return sorted({day for days in self.rows.values() for day in days})

    def weekdays(self) -> frozenset[int]:
        """Weekdays that usually have rows. A closed Sunday isn't a gap."""
        known = self.dates()
        every = Counter(day.weekday() for day in Span(known[0], known[-1]).each())
        seen = Counter(day.weekday() for day in known)
        return frozenset(day for day, n in every.items() if seen[day] >= n / 2)

    def expected(self, span: Span) -> int:
        """Rows that a unit without gaps has in these days."""
        known = self.dates()
        if usual_step(known) > 1:
            return sum(day in span for day in known)
        usual = self.weekdays()
        return sum(day.weekday() in usual for day in span.each())

    def covered(self, span: Span) -> float:
        """Days the rows stand for. 31 days can hold four weekly rows or five."""
        step = usual_step(self.dates())
        if step == 1:
            step = 7 / max(1, len(self.weekdays()))
        return self.expected(span) * step or span.days


@dataclass(frozen=True)
class Movement:
    """How a number moved from one period to the next, for one group."""

    before: float
    now: float
    parts: tuple[tuple[float, float], ...]  # each segment's variance and unit count


def read_trial(folder: Path) -> Trial:
    path, problems = folder / "trial.toml", Problems()
    text = read_text(path, "Write down the trial first, in this file.")
    try:
        raw = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise FileProblem(f"{path}: {error}. Fix that line.") from None
    required = ("version", "start", "end", "split")
    clean = read_entry(str(path), raw, TRIAL_KEYS, required, problems)
    if {"start", "end"} <= clean.keys() and clean["end"] <= clean["start"]:
        problems.add(str(path), "end isn't after start.", "Correct one of the dates.")
    problems.stop()
    return Trial(**clean)


def read_business(folder: Path, columns: Sequence[str]) -> Business:
    path, problems = folder / "business.csv", Problems()
    text = read_text(path, "Export one row for each unit and date into this file.")
    rows: dict[str, dict[date, dict[str, float | None]]] = {}
    segments: dict[str, str] = {}
    found: set[str] = set()
    for number, row in table(text, path, ("date", "unit", *columns), problems):
        where, unit = f"{path}, row {number}", row["unit"]
        found.update(row)
        try:
            day = date.fromisoformat(row["date"])
        except ValueError:
            fix = "Write it like 2027-01-31."
            problems.add(where, f"date is '{row['date']}'.", fix)
            continue
        if not unit:
            problems.add(where, "unit is empty.", "Name what this row belongs to.")
            continue
        values: dict[str, float | None] = {}
        for column in columns:
            value, wrong = read_amount(row[column])
            if wrong:
                problems.add(where, f"{column} {wrong}", "Use a number such as 1200.5.")
            values[column] = value
        if (values.get("advice_used") or 0) > (values.get("advice") or 0):
            fix = "Count only advice from the same row."
            problems.add(where, "advice_used is higher than advice.", fix)
        if day in rows.setdefault(unit, {}):
            fix = "Keep one row, or add them together."
            problems.add(where, f"{unit} appears twice on {day}.", fix)
        rows[unit][day] = values
        segment = row.get("segment", "")
        if segments.setdefault(unit, segment) != segment:
            problems.add(
                where,
                f"{unit} is in segment '{segment}' and in '{segments[unit]}'.",
                "Keep each unit in one segment for the whole file.",
            )
    problems.stop()
    return Business(path, rows, segments, frozenset(found))


def read_amount(text: str) -> tuple[float | None, str]:
    """Return the amount, or what is wrong with it. An empty one is unknown."""
    if not text:
        return None, ""
    try:
        value = float(text)
    except ValueError:
        value = math.nan
    if not math.isfinite(value):
        return None, f"is '{text}', which isn't a number."
    return (None, f"is {text}, which is below 0.") if value < 0 else (value, "")


def read_groups(path: Path) -> dict[str, str]:
    problems = Problems()
    groups: dict[str, str] = {}
    text = read_text(path, f"List every unit with its group, {WITH} or {WITHOUT}.")
    for number, row in table(text, path, ("unit", "group"), problems):
        where = f"{path}, row {number}"
        if row["group"] not in (WITH, WITHOUT):
            fix = f"Use {WITH} or {WITHOUT}."
            problems.add(where, f"group is '{row['group']}'.", fix)
        if row["unit"] in groups:
            problems.add(where, f"{row['unit']} appears twice.", "Remove one.")
        groups[row["unit"]] = row["group"]
    problems.stop()
    return groups


ADVICE = ("advice", "advice_used")


def columns_needed(goal: Goal) -> list[str]:
    assert goal.measure
    names = [goal.measure.top, goal.measure.bottom, *(w.column for w in goal.watch)]
    return list(dict.fromkeys(name for name in names if name))


def smallest_together(
    segments: Mapping[str, str], groups: Mapping[str, str]
) -> dict[str, str]:
    """Join segments that are too small to compare on their own."""
    parts: dict[str, list[str]] = {}
    for unit in groups:
        parts.setdefault(segments[unit], []).append(unit)

    def enough(units: list[str]) -> bool:
        sides = [sum(groups[u] == side for u in units) for side in (WITH, WITHOUT)]
        return min(sides if WITHOUT in groups.values() else sides[:1]) >= 2

    while len(parts) > 1 and not all(map(enough, parts.values())):
        first, second = sorted(parts, key=lambda name: (len(parts[name]), name))[:2]
        parts[f"{first or 'none'} + {second or 'none'}"] = parts.pop(first) + parts.pop(
            second
        )
    return {unit: name for name, units in parts.items() for unit in units}


def split_at_random(
    trial: Trial, units: Sequence[str], segments: Mapping[str, str]
) -> dict[str, str]:
    """Shuffle each segment and give half to the agent.

    The shuffle depends only on the names, version and start date. Planning again
    can't produce a luckier split, and anyone can repeat it.
    """

    def order(unit: str) -> str:
        text = "\n".join((trial.version, str(trial.start), unit, *sorted(units)))
        return hashlib.sha256(text.encode()).hexdigest()

    ranked = sorted(units, key=lambda unit: (segments[unit], order(unit)))
    # Alternating through the whole list keeps odd-sized segments balanced overall.
    first = int(order("")[0], 16) % 2
    return {unit: (WITH, WITHOUT)[(i + first) % 2] for i, unit in enumerate(ranked)}


# Measuring a movement


def movement(
    business: Business,
    columns: tuple[str, str],
    parts: Mapping[str, Sequence[str]],
    weights: Mapping[str, float],
    before: Span,
    now: Span,
) -> Movement:
    """Work out a number from totals in each segment, combined with fixed weights.

    Without a bottom column, the number is the total for a unit in 30 days. The
    variance comes from how differently the units behaved, not from the row count.

    A few giants tell less than many equal units. So each unit's pull grows with its
    share, and `worth` counts how many equal units the segment amounts to. Without
    this, a useless agent got credit in 12% of simulated trials instead of 3%.
    """
    top, bottom = columns
    length = {span: business.covered(span) / MONTH for span in (before, now)}

    def under(unit: str, span: Span) -> float:
        return business.total(unit, bottom, span) if bottom else length[span]

    values: dict[Span, float] = {}
    pulls: dict[str, dict[str, float]] = {name: {} for name in parts}
    worth: dict[str, float] = {name: math.inf for name in parts}
    for span, sign in ((before, -1), (now, 1)):
        rates, below, above = {}, {}, {}
        for name, units in parts.items():
            below[name] = sum(under(unit, span) for unit in units)
            above[name] = sum(business.total(unit, top, span) for unit in units)
            if weights[name] and not below[name]:
                raise ZeroDivisionError(f"{bottom} adds up to 0")
            rates[name] = above[name] / below[name] if below[name] else 0.0
        values[span] = sum(weights[name] * rates[name] for name in parts)
        if not values[span]:
            raise ZeroDivisionError(f"{top} adds up to 0")
        for name, units in parts.items():
            scale = weights[name] / (below[name] or 1) / values[span]
            squares = 0.0
            for unit in units:
                over, base = business.total(unit, top, span), under(unit, span)
                share = max(over / (above[name] or 1), base / (below[name] or 1))
                squares += share**2
                pull = (over - rates[name] * base) * scale
                pull /= math.sqrt(max(1 - share, 0.01))
                pulls[name][unit] = pulls[name].get(unit, 0) + sign * pull
            worth[name] = min(worth[name], 1 + 1 / squares if squares else math.inf)
    spread = tuple(
        (sum(pull**2 for pull in found.values()), min(worth[name], len(found)))
        for name, found in pulls.items()
    )
    return Movement(values[before], values[now], spread)


def fixed_weights(
    business: Business, bottom: str, strata: Mapping[str, str], before: Span
) -> dict[str, float]:
    """Each segment's share before the trial. A changing mix can't move the result."""
    sums: dict[str, float] = dict.fromkeys(strata.values(), 0.0)
    for unit, name in strata.items():
        sums[name] += business.total(unit, bottom, before) if bottom else 1
    total = sum(sums.values())
    if not total:
        raise ZeroDivisionError(f"{bottom} adds up to 0")
    return {name: value / total for name, value in sums.items()}


def within(t: float, freedom: int) -> float:
    """Return the share of Student's t distribution between -t and t."""
    angle = math.atan(t / math.sqrt(freedom))
    cosine, total = math.cos(angle), 0.0
    term = cosine if freedom % 2 else 1.0
    for step in range(1 + freedom % 2, freedom, 2):
        total += term
        term *= cosine**2 * step / (step + 1)
    if freedom % 2:
        return 2 / math.pi * (angle + math.sin(angle) * total)
    return math.sin(angle) * total


def reach(share: float, freedom: int) -> float:
    """How many standard errors either way hold this share of the results."""
    low, high = 0.0, 1e4
    for _ in range(80):
        middle = (low + high) / 2
        low, high = (middle, high) if within(middle, freedom) < share else (low, middle)
    return high


def freedom(parts: Sequence[tuple[float, float]]) -> int:
    """Welch's approximation, so a small and uneven group widens the range."""
    total = sum(spread for spread, _ in parts)
    if not total:
        return max(1, int(sum(count - 1 for _, count in parts)))
    return max(1, int(total**2 / sum(s**2 / (count - 1) for s, count in parts)))


def ranged(log_change: float, parts: Sequence[tuple[float, float]]) -> Json:
    if any(count < 2 for _, count in parts):
        # One unit can't show how much units differ, so any range would be made up.
        return {"change": math.expm1(log_change), "low": None, "high": None}
    margin = reach(SURE, freedom(parts)) * math.sqrt(sum(s for s, _ in parts))
    margin = min(margin, 20.0)  # anything wider says nothing and would overflow
    change, low, high = (math.expm1(log_change + part) for part in (0, -margin, margin))
    return {"change": change, "low": low, "high": high}


def direction(about: Measure, found: Json) -> str:
    """Judge a range by the ends that fit it, not by its middle."""
    least, most = found["low"], found["high"]
    if least is None:
        return "unclear"
    if about.better == "lower":
        least, most = -most, -least
    if most < about.worthwhile:
        return "worse" if most < 0 else "small"
    return "better" if least > 0 else "unclear"


# Planning


def detectable(
    goal: Goal,
    trial: Trial,
    business: Business,
    groups: Mapping[str, str],
    strata: Mapping[str, str],
    today: date,
) -> tuple[float, int] | None:
    """Estimate the smallest change the trial would notice, from settled history.

    Compares two neighboring periods in which nothing was tried. Returns the change
    and the days in each period, or None without enough history.
    """
    assert goal.measure
    settled = today - timedelta(days=goal.measure.settles_after_days)
    dates = [day for day in business.dates() if day <= min(settled, trial.start)]
    if len(dates) < 2:
        return None
    step = usual_step(dates)
    room = (dates[-1] - dates[0]).days + step
    days = min(trial.days, room // 2 // step * step)
    if not days:
        return None
    middle = dates[-1] - timedelta(days=days)
    before = Span(middle - timedelta(days=days - 1), middle)
    now = Span(middle + ONE_DAY, dates[-1])
    parts = by_stratum(strata, strata)
    try:
        found = movement(
            business,
            (goal.measure.top, goal.measure.bottom),
            parts,
            fixed_weights(business, goal.measure.bottom, strata, before),
            before,
            now,
        )
    except ZeroDivisionError:
        return None
    spreads = []
    for (spread, worth), units in zip(found.parts, parts.values(), strict=True):
        for side in (WITH, WITHOUT):
            if members := sum(groups[unit] == side for unit in units):
                portion = members / len(units)
                spreads.append((spread / portion, max(worth * portion, 1.1)))
    error = math.sqrt(sum(spread for spread, _ in spreads))
    free = freedom(spreads)
    size = (reach(SURE, free) + reach(2 * POWER - 1, free)) * error
    lower = goal.measure.better == "lower"
    return (-math.expm1(-size) if lower else math.expm1(size)), days


def usual_step(dates: Sequence[date]) -> int:
    """Days between rows: 1 for daily results, 7 for weekly ones."""
    gaps = sorted((b - a).days for a, b in zip(dates, dates[1:], strict=False))
    return gaps[len(gaps) // 2] if gaps else 1


def by_stratum(strata: Mapping[str, str], units: Iterable[str]) -> dict[str, list[str]]:
    parts: dict[str, list[str]] = {}
    for unit in units:
        parts.setdefault(strata[unit], []).append(unit)
    return parts


def rules_of(goal: Goal, trial: Trial, groups: Mapping[str, str]) -> Json:
    """Everything that would change the answer, in a form that can be saved."""
    return {
        "goal.toml measure": asdict(goal.measure) if goal.measure else None,
        "goal.toml watch": [asdict(watch) for watch in goal.watch],
        "trial.toml": {k: str(v) for k, v in asdict(trial).items() if v is not None},
        "groups.csv": dict(sorted(groups.items())),
    }


def read_goal(folder: Path) -> tuple[Goal, Measure]:
    path, problems = folder / "goal.toml", Problems()
    goal = parse_goal(read_text(path, "Start with goal-to-checks."), path, problems)
    problems.stop()
    if not goal.measure:
        raise FileProblem(
            f"{path}: has no [measure]. Add the business number this trial should "
            "move, as shown in the ship-check guide to files."
        )
    return goal, goal.measure


def planned_for(plan: Json) -> Span:
    rules = plan["rules"]["trial.toml"]
    return Span(*(date.fromisoformat(rules[key]) for key in ENDS))


def overlap(one: Span, other: Span) -> bool:
    return one.first <= other.last and other.first <= one.last


def standing(trials: Sequence[tuple[str, Json]]) -> list[tuple[str, Json]]:
    """Plans that still count. A later plan replaces one for the same days."""
    return [
        (name, plan)
        for number, (name, plan) in enumerate(trials, 1)
        if not any(
            overlap(planned_for(plan), planned_for(later))
            for _, later in trials[number:]
        )
    ]


def run_plan_trial(args: argparse.Namespace) -> int:
    folder, today = args.folder, args.today or date.today()
    goal, about = read_goal(folder)
    trial = read_trial(folder)
    business = read_business(folder, columns_needed(goal))
    dates = business.dates()
    recent = min(trial.before.last, dates[-1] if dates else today)
    window = Span(recent - timedelta(days=trial.days - 1), recent)
    units = sorted(
        u for u, days in business.rows.items() if any(d in window for d in days)
    )
    if not units:
        raise FileProblem(
            f"{business.path}: has no rows before {trial.start}. The trial needs the "
            f"{trial.days} days before it to compare with."
        )
    decisions, path = Decisions(folder), folder / "groups.csv"
    trials = decisions.of("trial")
    earlier = [r for _, r in trials if r["version"] == trial.version]
    if trial.split == "random":
        groups = split_at_random(trial, units, business.segments)
        known = [groups, *(r["rules"]["groups.csv"] for _, r in trials)]
        if path.exists() and read_groups(path) not in known:
            raise FileProblem(
                f"{path}: already holds groups that this trial didn't make. Move it "
                'away for a new random split, or use split = "matched" to keep it.'
            )
    elif trial.split == "matched":
        groups = read_groups(path)
        if gone := sorted(set(units) ^ set(groups)):
            raise FileProblem(
                f"{path}: {', '.join(gone[:5])} should be in this file and in the "
                f"latest rows of {business.path.name}. Add the missing lines or remove "
                "the extra ones."
            )
    else:
        groups = dict.fromkeys(units, WITH)
    rules = rules_of(goal, trial, groups)
    file = ""
    for name, old in standing(trials):
        dates = planned_for(old)
        if old["rules"] == rules:
            file = name
        elif dates.first <= today and overlap(dates, Span(trial.start, trial.end)):
            changed = " and ".join(
                k for k, rule in rules.items() if rule != old["rules"][k]
            )
            raise FileProblem(
                f"{folder}: the trial in decisions/{name} started on {dates.first}, so "
                f"{changed} can't change now. Put it back, or plan a "
                f"new one that starts after {dates.last}."
            )
    if trial.split == "random" and today > trial.start and not file:
        raise FileProblem(
            f"{folder / 'trial.toml'}: start was {trial.start}. A random split has to "
            "be made before the trial starts. Pick a later start."
        )
    strata = smallest_together(business.segments, groups)
    sizes = {side: list(groups.values()).count(side) for side in (WITH, WITHOUT)}
    few = sizes[WITH] < LEAST or (trial.split != "none" and sizes[WITHOUT] < LEAST)
    found = None if few else detectable(goal, trial, business, groups, strata, today)
    plan: Json = {
        "version": trial.version,
        "rules": rules,
        "strata": strata,
        "late": today > trial.start,
        "detectable": found[0] if found else None,
    }
    again = len(earlier) + (not file)
    if trial.split == "random":
        with path.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerows([("unit", "group"), *sorted(groups.items())])
    saved = file or decisions.add(f"trial-{trial.version}", {"type": "trial", **plan})

    warnings = []
    gone = [name for name in ADVICE if name not in business.columns]
    if trial.advice_used and gone:
        warnings.append(
            f"{business.path.name} has no {' or '.join(gone)} column yet. The result "
            "can't be read without it, so add it from the first day."
        )
    if few:
        warnings.append(
            f"Too few {trial.units} to answer the question. Use at least {LEAST} in "
            "each group, or luck alone can look like an effect."
        )
    elif not found:
        warnings.append(
            "The smallest change it could detect is unknown, because there aren't two "
            f"periods of settled results in {business.path.name}. Add older rows."
        )
    elif found[0] > about.worthwhile:
        need = math.log1p(
            max(-0.999, -found[0] if about.better == "lower" else found[0])
        )
        want = -about.worthwhile if about.better == "lower" else about.worthwhile
        times = (need / math.log1p(want if want > -1 else -0.999)) ** 2
        warnings.append(
            f"This trial would often miss a change of {percent(about.worthwhile)}, "
            "which you said is worth having. It needs about "
            f"{max(2, math.ceil(times))} times as many {trial.units} or more time."
        )
    if trial.split == "none":
        warnings.append(
            "Without a comparison group, the cause will stay unknown even if the "
            'number moves. Use split = "random" if you can.'
        )
    if trial.days < STEADY and trial.days % 7:
        text = (
            f"{trial.days} days isn't a whole number of weeks, so the days before the "
            "trial include other weekdays. A quiet weekend could look like an effect."
        )
        if not plan["late"]:
            better = trial.end + timedelta(days=7 - trial.days % 7)
            text += f" End it on {better} instead."
        warnings.append(text)
    if plan["late"] and not file:
        warnings.append(
            "This plan was made after the start, so the groups could have been picked "
            "by someone who had seen results."
        )
    ready = trial.end + timedelta(days=about.settles_after_days)
    if args.json:
        kept = {"file": saved, "groups": sizes, "ready": str(ready)}
        print(json.dumps(plan | kept | {"warnings": warnings}, indent=2))
        return 0
    lines = [f"TRIAL PLANNED   {trial.version}   {trial.start} to {trial.end}", ""]
    add = partial(lay_out, lines)
    add("Measure", f"{about.name}, {about.better} is better")
    split = f"{sizes[WITH]} with the agent"
    if sizes[WITHOUT]:
        how = "at random" if trial.split == "random" else "by you"
        split += f", {sizes[WITHOUT]} without it. Picked {how}, in groups.csv."
    add("Groups", f"{len(groups)} {trial.units}: {split}")
    names = [name for name in dict.fromkeys(strata.values()) if name]
    if len(names) > 1:
        add("Compared", f"Within {', '.join(names)}")
    if found:
        text = f"A change of about {percent(found[0])} or more, 4 times out of 5"
        text += f", if it helps all {trial.units} about equally."
        text += f" Estimated from two periods of {found[1]} days."
        if found[1] < trial.days:
            text += " Older rows would make this more exact."
        add("Could detect", text)
    for warning in warnings:
        add("Warning", warning)
    if again > 1:
        add("Note", f"A trial of {trial.version} has now been planned {again} times.")
    verdict = next(
        (
            r["result"]["verdict"]
            for _, r in reversed(decisions.of("comparison"))
            if r["new"] == trial.version
        ),
        None,
    )
    if verdict != SAFE:
        said = f"says {verdict}" if verdict else "hasn't been run"
        add("Note", f"The ship check of {trial.version} {said}.")
    if trial.split != "none":
        add("Next", f"Use {trial.version} only for the {WITH} group until {trial.end}.")
    add(
        "" if trial.split != "none" else "Next",
        f"The last results settle on {ready}. Then run result.",
    )
    word = "Already planned" if file else "Saved"
    lines += ["", f"{word} in decisions/{saved}. Changing the rules needs a new plan."]
    print("\n".join(lines))
    return 0


# Reading the answer


def gaps_in(
    business: Business,
    trial: Trial,
    groups: Mapping[str, str],
    columns: Sequence[str],
    now: Span,
    totals: bool,
) -> tuple[list[str], list[str]]:
    """Return what blocks an answer, and what only deserves a note.

    `totals` says that some number is a plain total, where a missing row is a loss.
    """
    missing, notes = [], []
    known = business.dates()
    step = usual_step(known)
    dates = [day for day in known if day in now]

    def skipped(first: date, last: date) -> bool:
        gap = Span(first, last)
        return gap.days >= step if step > 1 else business.expected(gap) > 0

    if not dates or skipped(dates[-1] + ONE_DAY, now.last):
        stop = max((day for day in known if day <= now.last), default=None)
        where = f"stops on {stop}" if stop else "is empty"
        return [f"{business.path.name} {where}. Add rows up to {now.last}."], []
    if skipped(trial.before.first, known[0] - ONE_DAY):
        begins = f"{business.path.name} starts on {known[0]}"
        return [f"{begins}. Add rows from {trial.before.first}."], []
    for span, words in ((trial.before, "before"), (now, "during")):
        absent = [
            unit
            for unit in groups
            if not any(day in span for day in business.rows.get(unit, {}))
        ]
        if absent:
            missing.append(
                f"No rows {words} the trial for {', '.join(absent[:5])}"
                f"{f' and {len(absent) - 5} more' if len(absent) > 5 else ''}. "
                "If nothing happened, add a row with 0."
            )
        for column in columns:
            if column.startswith("advice") and span is not now:
                continue
            empty = [
                f"{unit} on {day}"
                for unit in groups
                for day, row in sorted(business.rows.get(unit, {}).items())
                if day in span
                and row[column] is None
                and not (column.startswith("advice") and groups[unit] == WITHOUT)
            ]
            if empty:
                more = f" and {len(empty) - 3} more" if len(empty) > 3 else ""
                missing.append(f"{column} is empty for {', '.join(empty[:3])}{more}.")
    if missing:
        return missing, notes

    absent_rows, expected = 0, 0
    for side, name in ((WITH, "with the agent"), (WITHOUT, "without it")):
        units = [unit for unit in groups if groups[unit] == side]
        shares: list[tuple[float, str]] = []
        for span, words in ((trial.before, "before the trial"), (now, "during it")):
            have = sum(day in span for unit in units for day in business.rows[unit])
            full = len(units) * max(1, business.expected(span))
            expected += full
            absent_rows += max(0, full - have)
            if units:
                shares.append((have / full, f"{have} of {full} rows {name} {words}"))
        # The same share missing in both periods doesn't look like a change.
        if totals and shares and max(shares)[0] - min(shares)[0] > UNEVEN:
            missing.append(
                f"There are {min(shares)[1]}, and {max(shares)[1]}. Add the missing "
                "ones, with 0 where nothing happened."
            )
    if missing:
        return missing, notes
    if absent_rows:
        notes.append(
            f"{absent_rows} of {expected} expected rows are absent. They count as "
            "nothing happened. Add them if something did."
        )
    return missing, notes


def headline(number: str, agent: str, effect: str, tested: bool, cost: bool) -> str:
    """Say both answers in one line. `effect` is what the agent did to the number."""
    words = {
        MOVED: "MOVED",
        FELL: "GOT WORSE",
        STILL: "DIDN'T MOVE ENOUGH",
        UNCLEAR: "CAN'T TELL IF IT MOVED",
    }[number]
    how = "POSSIBLY" if agent == POSSIBLE else "LIKELY"
    if not tested:
        cause = "AGENT NOT REALLY TESTED"
    elif agent == UNKNOWN:
        cause = "CAUSE UNKNOWN"
    elif agent == UNCLEAR:
        if number == UNCLEAR:
            return f"CAN'T TELL YET{', AT A COST' if cost else ''}"
        cause = "CAN'T TELL IF IT WAS THE AGENT"
    elif agent == UNLIKELY:
        cause = "PROBABLY NOT THE AGENT"
        if number in (STILL, UNCLEAR):
            cause = "THE AGENT CHANGED LITTLE"
    elif (effect, number) in (("better", MOVED), ("worse", FELL)):
        cause = f"{how} THE AGENT"
    elif effect == "better":
        less = "LESS THAN" if number == FELL else "BUT BETTER THAN"
        cause = (
            f"{how} {less} WITHOUT THE AGENT"
            if how == "POSSIBLY"
            else (f"{less} WITHOUT THE AGENT")
        )
    else:
        cause = "BUT WORSE THAN WITHOUT THE AGENT"
    return f"{words}, {cause}{', AT A COST' if cost else ''}"


def next_step(result: Json, effect: str, behaved: bool | None) -> str:
    """Combine what the tests said about behavior with what the number did."""
    version, name = result["version"], result["measure"]
    agent, number = result["agent"], result["number"]
    if result["tested"] is False:
        return (
            f"Find out why people set the advice aside. This says nothing about "
            f"whether {version} works."
        )
    if agent == UNKNOWN:
        return (
            f"Give {version} to half of the {result['units']}, picked at random, to "
            "learn whether the agent did this."
        )
    if effect == "worse":
        return f"Stop using {version} and look for the behavior that did this."
    if result["cost"]:
        costs = " and ".join(result["cost"])
        if effect == "better":
            return (
                f"Decide whether the gain is worth what happened to {costs}. That is "
                "the goal owner's call."
            )
        return (
            f"Pause {version} and find out what happened to {costs}. There's no clear "
            "gain to weigh against it."
        )
    if effect == "better":
        if behaved:
            return (
                f"Keep {version}. Add the behavior that improved to cases.csv as "
                "protect cases, so a later change can't undo it."
            )
        return (
            f"Keep {version}. No saved ship check shows which behavior improved, so "
            "find it and add a check for it."
        )
    if effect == "unclear":
        return (
            f"Repeat the trial with more {result['units']} or more time. This one "
            f"can't separate the agent from chance."
        )
    if behaved:
        return (
            f"{version} behaves better, but {name} hardly noticed. The `because` in "
            "goal.toml is probably wrong. Go back to goal-to-checks and pick another."
        )
    credit = (
        "Don't credit the agent. Something else moved it. " if number == MOVED else ""
    )
    return f"{credit}Drop {version}, or find out what stopped it from helping."


def work_out(
    goal: Goal,
    about: Measure,
    trial: Trial,
    business: Business,
    groups: Mapping[str, str],
    strata: Mapping[str, str],
    now: Span,
    behaved: bool | None,
) -> Json:
    """Answer both questions from the settled rows."""
    before, columns = trial.before, (about.top, about.bottom)
    sides = {
        side: by_stratum(strata, [u for u in strata if groups[u] == side])
        for side in (WITH, WITHOUT)
    }
    weights = fixed_weights(business, about.bottom, strata, before)
    moves, shown = {}, {}
    for side, parts in sides.items():
        if parts:
            found = movement(business, columns, parts, weights, before, now)
            moves[side] = found
            shown[side] = {
                "before": found.before,
                "now": found.now,
                "units": sum(map(len, parts.values())),
            } | ranged(math.log(found.now / found.before), found.parts)

    advice = None
    if trial.advice_used:
        mine = [unit for unit in strata if groups[unit] == WITH]
        given, used = (
            sum(business.total(unit, column, now) for unit in mine) for column in ADVICE
        )
        advice = {"used": used, "given": given, "needed": trial.advice_used}
    tested = None
    if advice:
        tested = advice["given"] > 0 and (
            advice["used"] / advice["given"] >= advice["needed"]
        )

    effect, fact = "unclear", None
    agent = UNKNOWN
    enough = min(side["units"] for side in shown.values()) >= LEAST
    if WITHOUT in moves:
        a, b = moves[WITH], moves[WITHOUT]
        change = math.log(a.now / a.before) - math.log(b.now / b.before)
        fact = ranged(change, (*a.parts, *b.parts))
        effect = direction(about, fact) if enough else "unclear"
        fact["helped"] = effect == "better"
        credit = LIKELY if trial.split == "random" else POSSIBLE
        agent = {"small": UNLIKELY, "unclear": UNCLEAR}.get(effect, credit)
    if tested is False:
        agent = UNKNOWN
    number = {
        "better": MOVED,
        "worse": FELL,
        "small": STILL,
        "unclear": UNCLEAR,
    }[direction(about, shown[WITH]) if enough else "unclear"]

    watched = [watch_one(w, business, sides, strata, before, now) for w in goal.watch]
    cost = [row["name"] for row in watched if row["over"]]
    result: Json = {
        "number": number,
        "agent": agent,
        "tested": tested,
        "measure": about.name,
        "better": about.better,
        "worthwhile": about.worthwhile,
        "per_unit": not about.bottom,
        "version": trial.version,
        "units": trial.units,
        "split": trial.split,
        "with": shown[WITH],
        "without": shown.get(WITHOUT),
        "effect": fact,
        "watch": watched,
        "cost": cost,
        "advice": advice,
    }
    title = headline(number, agent, effect, tested is not False, bool(cost))
    return {"headline": title} | result | {"next": next_step(result, effect, behaved)}


def watch_one(
    watch: Watch,
    business: Business,
    sides: Mapping[str, Mapping[str, list[str]]],
    strata: Mapping[str, str],
    before: Span,
    now: Span,
) -> Json:
    """Compare one number that has to hold, using totals for each unit and day."""
    weights = fixed_weights(business, "", strata, before)

    length = {span: business.covered(span) for span in (before, now)}

    def average(side: str, span: Span) -> float:
        return sum(
            weights[name]
            * sum(business.total(unit, watch.column, span) for unit in units)
            / len(units)
            / length[span]
            for name, units in sides[side].items()
        )

    old, new = average(WITH, before), average(WITH, now)
    expected = old
    if sides[WITHOUT]:
        was, became = average(WITHOUT, before), average(WITHOUT, now)
        if was and became:
            expected = old * became / was
        elif not old and not was:
            expected = became  # it started for everyone
        elif was and (watch.allowed_drop is not None or not new):
            expected = 0.0  # it stopped for everyone
    # A rise from 0 has no percentage, and it's more than any allowed rise.
    change = new / expected - 1 if expected else (None if new else 0.0)
    if watch.allowed_drop is not None:
        allowed = -watch.allowed_drop
        over = change is not None and change < allowed
    else:
        allowed = watch.allowed_rise or 0.0
        over = change is None or change > allowed
    row = {"name": watch.name, "change": change, "allowed": allowed, "over": over}
    return row | {"now": new * MONTH}


def waiting(trial: Trial, about: Measure, reason: str, **more: Any) -> Json:
    """The answer while there is nothing to judge yet."""
    return {
        "headline": "CAN'T TELL YET",
        "number": UNCLEAR,
        "agent": UNCLEAR,
        "tested": None,
        "measure": about.name,
        "version": trial.version,
        "units": trial.units,
        "split": trial.split,
        "with": None,
        "without": None,
        "effect": None,
        "watch": [],
        "cost": [],
        "advice": None,
        "unsettled_days": 0,
        "newcomers": 0,
        "missing": [],
        "notes": [],
        "final": False,
        "next": reason,
    } | more


def run_result(args: argparse.Namespace) -> int:
    folder, today = args.folder, args.today or date.today()
    decisions = Decisions(folder)
    if not (plans := decisions.of("trial")):
        raise FileProblem(
            f"{folder / 'decisions'}: has no planned trial. Run plan-trial before the "
            "trial starts, so the rules can't be chosen after seeing the results."
        )
    goal, about = read_goal(folder)
    trial = read_trial(folder)
    asked = Span(trial.start, trial.end)
    file, plan = next(
        ((name, p) for name, p in standing(plans) if planned_for(p) == asked), plans[-1]
    )
    path = folder / "groups.csv"
    groups = plan["rules"]["groups.csv"]
    current = groups if trial.split == "none" else read_groups(path)
    rules = rules_of(goal, trial, current)
    if changed := [name for name, rule in rules.items() if rule != plan["rules"][name]]:
        reason = (
            f"{' and '.join(changed)} changed after the plan in decisions/{file}. Put "
            "it back to read this trial, or plan a new one that starts after "
            f"{plan['rules']['trial.toml']['end']}."
        )
        return answer_result(waiting(trial, about, reason), args)
    saved = [r["result"] for _, r in decisions.of("result") if r["plan"] == file]
    settle = timedelta(days=about.settles_after_days)
    ready = trial.end + settle
    half = trial.start + timedelta(days=math.ceil(trial.days / 2) - 1)
    first = max(trial.end + ONE_DAY, half + settle)
    if today < first:
        state = (
            f"The trial runs until {trial.end}."
            if today <= trial.end
            else "Too few results have settled."
        )
        reason = f"{state} A first answer is possible on {first}, the final on {ready}."
        return answer_result(waiting(trial, about, reason), args)
    now = Span(trial.start, min(trial.end, today - settle))
    if saved and not saved[-1]["final"] and now.last < trial.end:
        return answer_result(saved[-1], args)

    columns = [*columns_needed(goal), *(ADVICE if trial.advice_used else ())]
    business = read_business(folder, columns)
    whole = Span(trial.start, trial.end)
    extra: Json = {
        "unsettled_days": whole.days - now.days,
        "newcomers": sum(
            unit not in groups and any(day in whole for day in days)
            for unit, days in business.rows.items()
        ),
        "final": now.last == trial.end,
    }
    totals = not about.bottom or bool(goal.watch)
    missing, notes = gaps_in(business, trial, groups, columns, now, totals)
    if missing and not (saved and saved[-1]["final"]):
        reason = f"Fill the gaps in {business.path.name}, then run this again."
        result = waiting(trial, about, reason, missing=missing, **extra)
        return answer_result(result, args)
    behaved = next(
        (
            any(row["result"] == "better" for row in record["result"]["checks"])
            for _, record in reversed(decisions.of("comparison"))
            if record["new"] == trial.version
        ),
        None,
    )
    try:
        result = (
            work_out(goal, about, trial, business, groups, plan["strata"], now, behaved)
            | extra
        )
    except ZeroDivisionError as problem:
        reason = (
            f"{problem} in one group, so {about.name} has no value there. Check that "
            f"column in {business.path.name}, or use larger {trial.units} or a longer "
            "trial."
        )
        return answer_result(waiting(trial, about, reason, **extra), args)
    if saved and saved[-1]["final"]:
        keep = saved[-1]
        same = ("with", "without", "effect", "watch", "advice")
        if missing or any(keep[key] != result[key] for key in same):
            note = f"{business.path.name} changed again since. This answer stays."
            keep = keep | {"notes": [*keep["notes"], note]}
        return answer_result(keep, args)
    if min(result[key]["units"] for key in ("with", "without") if result[key]) < LEAST:
        notes.append(f"Too few {trial.units}. Use at least {LEAST} in each group.")
    if plan["late"]:
        notes.append("The trial was planned after it had started.")
    if (tries := sum(p["version"] == trial.version for _, p in plans)) > 1:
        notes.append(
            f"A trial of {trial.version} was planned {tries} times. Repeating one "
            "until it works would credit luck."
        )
    if saved:
        notes.append(f"Updates the first answer: {saved[0]['headline']}.")
    if not extra["final"]:
        result["next"] = (
            f"Run this again on {ready}, when the last results have settled. That "
            "answer is final."
        )
    result |= {"missing": [], "notes": notes}
    decisions.add(
        f"result-{trial.version}", {"type": "result", "plan": file, "result": result}
    )
    return answer_result(json.loads(json.dumps(result)), args)


def compared(change: float) -> str:
    """Put a relative change in words."""
    size = percent(abs(change))
    if change > 9:
        return "more than 10 times higher"
    return "0%" if size == "0%" else f"{size} {'lower' if change < 0 else 'higher'}"


def between(about: Json) -> str:
    """Put a range in words, naming the direction once if both ends share it."""
    if about["low"] is None:
        return "from too few to say how sure that is"
    ends = sorted((about["low"], about["high"]), key=abs)
    if ends[0] * ends[1] > 0 and max(ends) <= 9:
        return f"likely between {percent(abs(ends[0]))} and {compared(ends[1])}"
    return f"likely between {compared(about['low'])} and {compared(about['high'])}"


def signed(change: float) -> str:
    return "0%" if abs(change) < 0.005 else f"{change:+.0%}"


def show_result(result: Json) -> str:
    lines = [f"{result['headline']}   {result['measure']}", ""]
    add = partial(lay_out, lines)
    for label, key in (("With the agent", "with"), ("Without it", "without")):
        if side := result[key]:
            sizes = f"{amount(side['before'], '')} -> {amount(side['now'], '')}"
            count = f"{side['units']} {result['units']}"
            add(label, f"{sizes} ({signed(side['change'])}, {count})")
    if fact := result["effect"]:
        add("Agent's effect", f"about {compared(fact['change'])}, {between(fact)}")
        if fact["helped"] and abs(fact["change"]) < result["worthwhile"]:
            add(
                "",
                f"Less than the {percent(result['worthwhile'])} you said is worth "
                "having, though the range still includes it.",
            )
    elif side := result["with"]:
        add("Change", f"about {compared(side['change'])}, {between(side)}")
    beside = ", next to the other group" if result["without"] else ""
    for row in result["watch"]:
        change = row["change"]
        words = signed(change) if change is not None else "held up better"
        if change is None and row["over"]:
            words = f"rose from 0 to {amount(row['now'], '')} for each in {MONTH} days"
        add("Watched", f"{row['name']} {words} (allowed {row['allowed']:+.0%}){beside}")
    if advice := result["advice"]:
        add(
            "Advice used",
            f"{advice['used']:g} of {advice['given']:g} suggestions "
            f"(needed {percent(advice['needed'])})",
        )
    if days := result["unsettled_days"]:
        add("Left out", f"{days} days of results that haven't settled")
    if count := result["newcomers"]:
        add(
            "Left out",
            f"{count} of the {result['units']}, because the plan didn't include them",
        )
    if result["missing"]:
        add("Missing", *result["missing"])
    add("Note", *result["notes"])
    add("Next", result["next"])
    if result["with"]:
        how = {
            "random": "Groups were split at random and compared",
            "matched": "Groups were picked by a person, so they may differ in other "
            "ways. They were compared",
            "none": "There was no comparison group. Results were compared",
        }[result["split"]]
        lines += ["", *textwrap.wrap(f"{how} within the same segments.", 90)]
        if result["per_unit"]:
            lines.append(
                f"Amounts are averages for one of the {result['units']}, for "
                f"every {MONTH} days."
            )
    return "\n".join(lines)


def answer_result(result: Json, args: argparse.Namespace) -> int:
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        asked = f"\nAnswered as of {args.today}." if args.today else ""
        print(show_result(result) + asked)
    credited = result["number"] == MOVED and result["agent"] in (LIKELY, POSSIBLE)
    return 0 if credited and result["effect"]["helped"] and not result["cost"] else 1


# Commands


def run_check(args: argparse.Namespace) -> int:
    folder, problems = args.folder, Problems()
    goal, cases, _ = read_rules(folder)
    found = {
        path.stem: read_runs(folder, path.stem, goal, cases, problems)
        for path in sorted((folder / "runs").glob("*.csv"))
    }
    read_reviews(folder, goal, found, problems)
    untested = untested_graders(folder, goal, problems)
    problems.stop()
    trial = ""
    if (folder / "trial.toml").exists():
        about = read_trial(folder)
        read_goal(folder)
        business = read_business(folder, columns_needed(goal))
        if (folder / "groups.csv").exists():
            read_groups(folder / "groups.csv")
        trial = f", a trial of {len(business.rows)} {about.units}"

    print(
        f"No problems found: {count(len(goal.checks), 'check')}, "
        f"{count(len(goal.limits), 'limit')}, {count(len(cases), 'case')}, "
        f"{count(len(found), 'results file')}{trial}."
    )
    advice = []
    if not goal.measure:
        advice.append("no [measure]. What number should move if the agent gets better?")
    elif not goal.watch:
        advice.append("no [[watch]]. What must stay healthy while the number improves?")
    if unexplained := [check.id for check in goal.checks if not check.because]:
        listed = ", ".join(unexplained)
        advice.append(f"no because for {listed}. Why should it move the number?")
    if bare := [c.id for c in goal.judged.values() if not (c.good and c.bad)]:
        listed = ", ".join(bare)
        advice.append(f"no good and bad example for {listed}. They settle arguments.")
    if not goal.limits:
        advice.append("no [[limit]]. What must never happen, even in a good month?")
    if not any(case.role == "protect" for case in cases.values()):
        advice.append("no protect case. What works today and has to keep working?")
    if few := small_labels(cases):
        advice.append(f"more cases for {few}. A label is judged from {GROUP} cases.")
    if untested:
        listed = ", ".join(row["id"] for row in untested)
        advice.append(f"the AI grader for {listed} isn't tested yet.")
    if advice:
        print("Worth adding:", *(f"- {line}" for line in advice), sep="\n")
    return 0


def run_lock(args: argparse.Namespace) -> int:
    goal, cases, listed = read_rules(args.folder)
    decisions = Decisions(args.folder)
    plan = decisions.plan()
    changes = rule_changes(plan, goal, cases) if plan else []
    used = plan and any(r["plan"] == plan.file for _, r in decisions.of("comparison"))
    if plan and plan.locked and not changes and not used:
        print(f"Already locked in decisions/{plan.file}.")
        return 0
    saved = decisions.save_plan(goal, listed, True, args.why)
    print(f"Locked in decisions/{saved.file}.")
    if changes:
        print(f"Changed since the last lock: {'; '.join(changes)}.")
    return 0


NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")


def answer(result: Json, as_json: bool) -> int:
    print(json.dumps(result, indent=2) if as_json else show(result))
    return 0 if result["verdict"] == SAFE else 1


def compare_receipts(args: argparse.Namespace) -> int:
    if args.minimum_gain < 1:
        raise FileProblem("--minimum-gain should be 1 or more.")
    paths = [Path(args.current), Path(args.new)]
    goal, cases, old, new = read_receipts(paths, args.minimum_gain, args.repeatable)
    note = "Receipts hold one run per case, so repeatability wasn't checked."
    history = History(
        notes=(note,) if args.repeatable else (),
        short="Receipts hold one run per case. If the agent always gives the same "
        "answer, add --repeatable. Otherwise save 5 runs per case as results files.",
    )
    return answer(compare(goal, cases, old, new, (), history), args.json)


def short(path: Path) -> str:
    """The end of a long path, which is the part a reader recognizes."""
    return "/".join(path.parts[-3:]) if path.is_absolute() else str(path)


def substance(record: Json) -> Json:
    """What a saved comparison found, without the lines that name files as typed."""
    wording = {"sources", "missing", "next"}
    kept = {key: value for key, value in record.items() if key != "saved_at"}
    result = {k: v for k, v in record["result"].items() if k not in wording}
    return kept | {"result": result}


def run_compare(args: argparse.Namespace) -> int:
    folder, problems = args.folder, Problems()
    if args.current.endswith(".json") and args.new.endswith(".json"):
        return compare_receipts(args)
    for name in (args.current, args.new):
        if not NAME.fullmatch(name) or name.endswith("-recheck"):
            raise FileProblem(
                f"'{name}' isn't a version name. Use the name of a file in "
                f"{folder / 'runs'} without .csv, made of letters, numbers, . _ and -"
            )
    if args.current == args.new:
        raise FileProblem("Give two different versions to compare.")
    goal, cases, listed = read_rules(folder)
    old, new = (
        read_version(folder, name, goal, cases, problems)
        for name in (args.current, args.new)
    )
    problems.stop()
    parts = {part.name: part for v in (old, new) for part in (v.main, v.recheck)}
    answers = read_reviews(folder, goal, parts, problems)
    untested = untested_graders(folder, goal, problems)
    problems.stop()

    decisions = Decisions(folder)
    history, plan = look_back(decisions, goal, cases, listed, old, new)

    def settle(version: Version) -> Version:
        return replace(
            version,
            main=apply_reviews(goal, version.main, answers),
            recheck=apply_reviews(goal, version.recheck, answers),
        )

    if not history.blocked:
        past = [record for _, record in decisions.of("comparison")]
        for review in dict.fromkeys(outdated_reviews(past, parts, answers)):
            problems.add(
                review.where,
                "was written before these results changed.",
                "Read the new run, then write in why what you saw.",
            )
        problems.stop()
    result = compare(goal, cases, settle(old), settle(new), untested, history)
    if not history.blocked:
        record = {
            "type": "comparison",
            "plan": plan.file,
            "current": old.name,
            "new": new.name,
            "runs": result["runs"],
            "result": json.loads(json.dumps(result)),
            "evidence": {name: part.evidence() for name, part in parts.items()},
            "reviews": {
                name: [
                    [case, check, run, review.value, review.by, review.why]
                    for (version, case, check, run), review in answers.items()
                    if version == name
                ]
                for name in parts
            },
        }
        last = decisions.comparisons(old.name, new.name)[-1:]
        if not last or substance(last[0]) != substance(record):
            decisions.add(f"{old.name}-to-{new.name}", record)
    return answer(result, args.json)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    shared = argparse.ArgumentParser(add_help=False)
    shared.add_argument(
        "--folder", type=Path, default=Path("quality"), help="Default: quality"
    )
    commands = parser.add_subparsers(dest="command", required=True)

    command = commands.add_parser("check", parents=[shared], help="Find file problems")
    command.set_defaults(run=run_check)

    command = commands.add_parser("lock", parents=[shared], help="Save the rules")
    command.add_argument("--why", default="", help="Reason for changing the rules")
    command.set_defaults(run=run_lock)

    command = commands.add_parser("compare", parents=[shared], help="Get a verdict")
    command.add_argument("current", help="The version you run today")
    command.add_argument("new", help="The version you want to ship")
    command.add_argument("--json", action="store_true", help="Print JSON")
    receipts = command.add_argument_group("for two saved receipts (.json)")
    receipts.add_argument(
        "--minimum-gain", type=int, default=1, help="Goal cases to gain. Default: 1"
    )
    receipts.add_argument(
        "--repeatable", action="store_true", help="It always gives the same answer"
    )
    command.set_defaults(run=run_compare)

    for name, run, words in (
        ("plan-trial", run_plan_trial, "Prepare a real trial of the new version"),
        ("result", run_result, "Did the number move, and was it the agent?"),
    ):
        command = commands.add_parser(name, parents=[shared], help=words)
        command.add_argument("--json", action="store_true", help="Print JSON")
        command.add_argument(
            "--today", type=date.fromisoformat, default=None, help="Default: today"
        )
        command.set_defaults(run=run)

    args = parser.parse_args(argv)
    try:
        return args.run(args)
    except FileProblem as problem:
        print(problem, file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
