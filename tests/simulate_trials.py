"""Run the real tool on invented trials whose true effect is known."""

import csv
import io
import json
import math
import random
import tempfile
from collections.abc import Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor
from contextlib import redirect_stdout
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import quality

GOAL = """\
goal = "invented"
[measure]
name = "cost per lead"
top = "spend"
{bottom}
better = "lower"
worthwhile = 0.10
settles_after_days = 14
[[check]]
id = "works"
says = "It works"
kind = "pass-fail"
worthwhile = 0.10
judged_by = "code"
"""
TRIAL = """\
version = "v2"
start = 2027-03-01
end = 2027-03-28
split = "{split}"
"""
START = date(2027, 3, 1)
FIRST_LOOK, LAST_LOOK = "2027-04-01", "2027-04-11"


@dataclass(frozen=True)
class World:
    """What happens to an invented business during the trial."""

    units: int = 48
    effect: float = 1.0  # what the agent truly does to the cost, 1.0 is nothing
    uneven: float = 0.0  # how much that differs from unit to unit
    season: float = 1.0  # what happens to everyone's cost
    easier: float = 1.0  # how many times more leads the easy segment gets
    drift: float = 0.12  # how much one unit's cost wanders each week
    sizes: float = 0.8  # how unequal the units are
    split: str = "random"
    ratio: bool = True  # False measures spend per unit instead


def one_trial(world: World, seed: int) -> list[dict[str, Any]]:
    """Plan a trial, live through it, and read both the first and final answer."""
    rng = random.Random(seed)
    names = [f"u{seed}-{i}" for i in range(world.units)]
    easy = {name: i % 3 > 0 for i, name in enumerate(names)}
    size = {name: rng.lognormvariate(3.4, world.sizes) for name in names}
    level = {name: rng.lognormvariate(0, 0.2) for name in names}

    def rows(
        first: date, weeks: int, trial: bool, groups: Mapping[str, str]
    ) -> list[tuple[object, ...]]:
        found = []
        for name in names:
            leads = size[name] / 4
            change = 1.0
            if trial:
                change = world.effect if groups.get(name) == "agent" else 1
                if world.uneven and groups.get(name) == "agent":
                    change *= rng.lognormvariate(-(world.uneven**2) / 2, world.uneven)
                change *= world.season
                leads *= world.easier if easy[name] else 1
            for week in range(weeks):
                level[name] *= rng.lognormvariate(0, world.drift)
                cost = (60 if easy[name] else 140) * level[name] * change
                count = max(0, round(rng.gauss(leads, math.sqrt(leads))))
                spend = leads * cost * rng.lognormvariate(0, 0.1)
                day = first + timedelta(days=7 * week + 6)
                segment = "easy" if easy[name] else "hard"
                found.append((day, name, segment, round(spend, 2), count))
        return found

    with tempfile.TemporaryDirectory() as place:
        folder = Path(place)
        bottom = 'bottom = "leads"' if world.ratio else ""
        (folder / "goal.toml").write_text(GOAL.format(bottom=bottom))
        (folder / "trial.toml").write_text(TRIAL.format(split=world.split))
        listed: list[tuple[object, ...]] = []

        def save() -> None:
            with (folder / "business.csv").open("w", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(("date", "unit", "segment", "spend", "leads"))
                writer.writerows(listed)

        def run(*args: str) -> dict[str, Any]:
            shown = io.StringIO()
            with redirect_stdout(shown):
                quality.main([*args, "--json", "--folder", place])
            return json.loads(shown.getvalue())

        for block in (12, 8, 4):
            listed += rows(START - timedelta(weeks=block), 4, False, {})
        save()
        plan = run("plan-trial", "--today", "2027-02-26")
        groups = {}
        if world.split == "random":
            with (folder / "groups.csv").open() as stream:
                groups = {r["unit"]: r["group"] for r in csv.DictReader(stream)}
        listed += rows(START, 4, True, groups)
        save()
        looks = [run("result", "--today", day) for day in (FIRST_LOOK, LAST_LOOK)]
    return [plan, *looks]


def trials(world: World, count: int, seed: int = 0) -> Sequence[list[dict[str, Any]]]:
    """Uses four processes."""
    with ProcessPoolExecutor(4) as pool:
        seeds = range(seed, seed + count)
        return list(pool.map(one_trial, [world] * count, seeds, chunksize=10))


def credited(look: Mapping[str, Any]) -> bool:
    """Did this answer give the agent credit for an improvement?"""
    return look["effect"] is not None and look["effect"]["helped"]


def share(found: Sequence[Any], test: Any) -> float:
    return sum(map(test, found)) / len(found)
