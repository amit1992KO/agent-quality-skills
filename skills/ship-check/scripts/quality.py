"""Turn a goal into checked files, then compare two versions of an agent.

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
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from pathlib import Path
from statistics import NormalDist, fmean, variance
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
# The chance of a lucky gain in one round. In simulations, an unchanged agent then
# looks better in about 2% of comparisons, even after three rounds.
LUCK = 0.0082
# A stable case is right 80% of the time or more. These bars keep the chance that any
# stable case is called lost under 5%: (case and check pairs, fewer passes needed).
RECHECK_BARS = ((6, 6), (18, 7), (63, 8), (248, 9), (math.inf, 10))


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
        elif kind is int:
            if type(value) is int and value > 0:
                clean[key] = value
            else:
                problems.add(
                    where, f"{key} is {value!r}.", "Use a whole number above 0."
                )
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
        for number, entry in enumerate(listed if isinstance(listed, list) else [], 1):
            label = entry.get("id", number) if isinstance(entry, dict) else number
            where = f"{path}, {name} {label}"
            clean = read_entry(where, entry, keys, required, problems)
            if clean.get("id") in seen:
                problems.add(where, "this id is used twice.", "Give each its own id.")
            if clean.get("kind") == "number" and "better" not in clean:
                problems.add(where, "better is missing.", 'Add better = "lower".')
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
    last: float = math.inf,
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
            if run:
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


def read_reviews(
    folder: Path, goal: Goal, runs: Mapping[str, Runs], problems: Problems
) -> dict[tuple[str, str, str, int], float]:
    """Read where a person confirmed (0) or cleared (1) an AI grader's answer."""
    path, judged = folder / "reviews.csv", goal.judged
    answers: dict[tuple[str, str, str, int], float] = {}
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
        elif (key := (row["version"], row["case"], check.id, run)) in answers:
            problems.add(where, "answers the same run twice.", "Remove one.")
        else:
            answers[key] = float(row["value"])
    return answers


def apply_reviews(
    goal: Goal, runs: Runs, answers: Mapping[tuple[str, str, str, int], float]
) -> Runs:
    judged = goal.judged
    values = {key: dict(seen) for key, seen in runs.values.items()}
    waiting = set()
    for (case, check), seen in values.items():
        if judged[check].judged_by != "ai":
            continue
        for run, value in seen.items():
            answer = answers.get((runs.name, case, check, run))
            if answer is not None:
                seen[run] = answer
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
                self.records.append((path.name, json.loads(path.read_text("utf-8"))))
            except (OSError, ValueError):
                raise FileProblem(
                    f"{path}: can't be read. Restore it from version control."
                ) from None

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
    (a, n), (b, m) = old, new
    ways = math.comb(n + m, a + b)
    return sum(math.comb(m, i) * math.comb(n, a + b - i) for i in range(b + 1)) / ways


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
    return change, change - margin, change + margin


def change_in_number(
    pairs: Sequence[tuple[list[float], list[float]]], z: float
) -> tuple[float, float, float]:
    """Return the relative change in the average, with its range."""
    old, new = (fmean(fmean(pair[side]) for pair in pairs) for side in (0, 1))
    if old <= 0:
        raise ValueError
    spread = [
        sum(variance(p[side]) / len(p[side]) for p in pairs if len(p[side]) > 1)
        for side in (0, 1)
    ]
    ratio = new / old
    margin = z * math.sqrt(spread[1] + ratio**2 * spread[0]) / len(pairs) / old
    return ratio - 1, ratio - 1 - margin, ratio - 1 + margin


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
        raise FileProblem(
            f"goal.toml, check {check.id}: the average in {old.name} isn't above 0, so "
            "a change has no percentage. Use a pass-fail check, such as 'under 5'."
        ) from None
    return row


def judge_limit(
    limit: Check, goal: Goal, cases: Cases, old: Version, new: Version, luck: float
) -> Json:
    totals: list[list[int]] = []
    where: list[str] = []
    waiting: list[str] = []
    for version in (old, new):
        where, waiting, judged = [], [], 0
        for runs, label in ((version.main, "run"), (version.recheck, "recheck run")):
            for case in cases:
                for run, value in sorted(runs.of(case, limit.id).items()):
                    judged += value is not None
                    if value == 0:
                        where.append(f"case {case}, {label} {run}")
                        if (case, limit.id, run) in runs.unreviewed:
                            waiting.append(where[-1])
        totals.append([len(where), judged])
    (a, n), (b, m) = totals
    row: Json = {
        "id": limit.id,
        "says": limit.says,
        "judged_by": limit.judged_by,
        "current": totals[0],
        "new": totals[1],
        "where": where,
        "waiting": waiting,
    }
    if not m:
        return row | {"status": "unknown"}
    if b:
        if len(waiting) == b:
            return row | {"status": "flagged"}
        return row | {"status": "less" if n and a / n > b / m else "broken"}
    fixed = a > 0 and (goal.repeatable or chance_of_fewer(*totals) <= luck)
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
    bar = next(needed for most, needed in RECHECK_BARS if len(pairs) <= most)
    lost: list[Json] = []
    improved, held, waiting = [], [], []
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
        elif fmean(b) < fmean(a):
            if goal.repeatable:
                lost.append(row | {"recheck": None})
                continue
            fresh = [
                v.recheck
                for v in (old, new)
                if all(
                    len(v.recheck.known(case, c)) == RECHECK
                    for c in applies(goal, cases[case])
                )
            ]
            if len(fresh) < 2:
                waiting.append(case)
                continue
            passes = [int(sum(runs.known(case, check))) for runs in fresh]
            if passes[0] - passes[1] >= bar:
                lost.append(row | {"recheck": passes})
            else:
                held.append(case)
    down = {*waiting, *(row["case"] for row in lost)}
    return {
        "lost": lost,
        "protected_down": sorted(c for c in down if cases[c].role == "protect"),
        "improved": sorted(set(improved)),
        "held": sorted(set(held) - set(waiting) - {row["case"] for row in lost}),
        "waiting": sorted(set(waiting)),
    }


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
        "missing": missing,
        "untested_graders": list(untested),
        "notes": list(history.notes),
        "sources": [short(old.main.path), short(new.main.path)],
        "judged_by": sorted({c.judged_by for c in goal.judged.values()}),
    }
    steady = unsteady(goal, cases, (old, new)) if goal.repeatable else []
    verdict, step = decide(goal, result, history, steady)
    waiting = result.pop("waiting")
    asked = verdict == UNCLEAR and step.startswith(RECHECK_STEP)
    return result | {
        "verdict": verdict,
        "next": step,
        "recheck": waiting if asked else [],
        "looks_worse": [] if asked else waiting,
    }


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
        return STOP, (
            "An AI grader flagged this. Have a person read those runs and add an "
            f"answer for each to reviews.csv ({','.join(REVIEWS)})."
        )
    if steady:
        return UNCLEAR, (
            f"Different answers to the same input: {'; '.join(steady[:3])}. Remove "
            f"repeatable = true from goal.toml, lock again and run each case {RUNS} "
            "times."
        )
    if any(row["role"] == "protect" for row in result["lost"]):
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
        if result["waiting"]:
            return UNCLEAR, (
                f"{RECHECK_STEP} Run {listing(result['waiting'])} {RECHECK} more times "
                f"on each version. Save the new runs, numbered 1 to {RECHECK}, as "
                f"runs/{old}-recheck.csv and runs/{new}-recheck.csv."
            )
        if "less" in status:
            return ASK, (
                "Decide whether breaking the limit less often is good enough to ship. "
                "Record why."
            )
        if result["lost"] or worse:
            lost = [row["case"] for row in result["lost"]]
            what = " and ".join([*(f"case {case}" for case in lost), *worse])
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
    if changes := rule_changes(plan, goal, cases):
        return History(
            blocked=f"The rules changed since they were locked: {'; '.join(changes)}. "
            "Undo that, or run lock and say why with --why."
        ), plan

    same_plan = [record for record in earlier if record["plan"] == plan.file]
    notes = []
    if not plan.locked:
        notes.append(
            "The rules were saved with the first comparison, not before it. "
            "Run lock first next time."
        )
    if before := [r for r in earlier if r["plan"] != plan.file and r["complete"]]:
        count = f"{len(before)} comparison{'s' if len(before) > 1 else ''}"
        first = decisions.plan(before[0]["plan"])
        changes = rule_changes(first, goal, cases) if first else []
        why = f"Reason given: {plan.why or 'none'}."
        notes.append(
            f"The rules changed after {count} of these versions: "
            f"{'; '.join(changes)}. {why}"
            if changes
            else f"This was started again after {count} of these versions, with the "
            f"same rules. {why}"
        )
    for version in (old, new):
        for part in (version.main, version.recheck):
            if any(
                replaced_results(record["evidence"].get(part.name, {}), part.evidence())
                for record in same_plan
            ):
                return History(
                    notes=tuple(notes),
                    blocked=f"Results in {part.path} changed after they were compared. "
                    "Restore them, or run lock and say why with --why.",
                ), plan
    runs = max(old.main.last, new.main.last)
    sizes = {record["runs"] for record in same_plan if record["complete"]} - {runs}
    return History(1 if goal.repeatable else len(sizes) + 1, tuple(notes)), plan


# Showing the answer


def percent(share: float) -> str:
    return f"{share:.1%}" if share < 0.1 else f"{share:.0%}"


def amount(value: float, unit: str) -> str:
    return f"{value:,.4g}{' ' + unit if unit else ''}"


def describe(row: Json, body: Json) -> str:
    """Put one check's change in words."""
    low, high = (f"{body[k] * 100:+.0f}" for k in ("low", "high"))
    if row["kind"] == "number":
        sizes = f"{amount(body['current'], '')} -> {amount(body['new'], row['unit'])}"
        change, unit = f"{body['change']:+.0%}", "%"
    else:
        (a, n), (b, m) = body["current"], body["new"]
        sizes = f"{a} of {n} runs -> {b} of {m}"
        change, unit = f"{body['change'] * 100:+.0f} points", " points"
    if low == high:
        return f"{sizes} ({change})"
    return f"{sizes} ({change}, likely between {low} and {high}{unit})"


TITLES = {
    "better": "Better",
    "worse": "Worse",
    "small": "Too small",
    "unclear": "Unclear",
    "unknown": "No results",
}


def show(result: Json) -> str:
    old, new = result["current"], result["new"]
    title = f"{result['verdict'].upper()}   {old} -> {new}"
    if not result["repeatable"]:
        title += f"   round {result['round']} of {ROUNDS}"
    lines = [title, ""]

    def add(label: str, *body: str) -> None:
        for part in body:
            for line in textwrap.wrap(part, 75, break_long_words=False) or [""]:
                lines.append(f"{label:<15}{line}".rstrip())
                label = ""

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
    for row in result["checks"]:
        add(TITLES[row["result"]], row["says"])
        if row["result"] != "unknown":
            add("", describe(row, row))
        if row.get("protected", {}).get("result") == "worse":
            add(
                "Worse",
                f"The same, on protected cases: {describe(row, row['protected'])}",
            )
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
    if total := result["cases"]["protect"]:
        text = f"{total - len(result['protected_down'])} of {total} cases still work"
        if result["held"]:
            text += f" (rechecked and held: {', '.join(result['held'])})"
        add("Protected", text)
    if result["improved"]:
        add("Better", f"Protected {listing(result['improved'])} improved")
    if waiting := result["recheck"] or result["looks_worse"]:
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
        f"Tested on the {total} cases you chose, {result['runs']} runs each. "
        "It can't speak for other cases.",
        f"Judged by {', '.join(result['judged_by']).replace('ai', 'an AI grader')}. "
        f"Results: {' and '.join(result['sources'])}",
    ]
    return "\n".join(lines)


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

    def count(number: int, word: str) -> str:
        return f"{number} {word}{'' if number == 1 else 's'}"

    print(
        f"No problems found: {count(len(goal.checks), 'check')}, "
        f"{count(len(goal.limits), 'limit')}, {count(len(cases), 'case')}, "
        f"{count(len(found), 'results file')}."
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
    used = decisions.records and decisions.records[-1][1]["type"] == "comparison"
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

    result = compare(goal, cases, settle(old), settle(new), untested, history)
    if not history.blocked:
        record = {
            "type": "comparison",
            "plan": plan.file,
            "current": old.name,
            "new": new.name,
            "runs": result["runs"],
            "complete": not result["missing"] and result["runs"] >= goal.runs_needed,
            "result": json.loads(json.dumps(result)),
            "evidence": {name: part.evidence() for name, part in parts.items()},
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

    args = parser.parse_args(argv)
    try:
        return args.run(args)
    except FileProblem as problem:
        print(problem, file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
