"""An invented ad market for the trial of v3, where the true effect is known.

    python3.12 -B examples/media-buying/market.py

120 campaigns run for twenty weeks. v1 sets every budget for the first fourteen. Then
the same six weeks are played twice, once with v1 everywhere and once with v3. A real
company sees only half of each. Comparing both in full gives the true effect.
"""

from __future__ import annotations

import argparse
import csv
import math
from collections.abc import Callable, Sequence
from datetime import date, timedelta
from pathlib import Path
from random import Random
from typing import NamedTuple

from agent import Answers, Question, budget_in

HERE = Path(__file__).resolve().parent
FIRST_DAY = date(2026, 10, 5)
HISTORY, TRIAL = 14, 6  # weeks
CAMPAIGNS = 120
SEED = 2027
TARGET = 100
CHEAP_SEASON = 0.85  # in the trial weeks a lead costs everyone 15% less


class Campaign(NamedTuple):
    name: str
    start: int  # weekly budget on the first day
    price: float  # dollars for a lead at that budget
    quality: float  # share of leads that sales accepts
    slow_sales: bool  # sales needs three weeks instead of one


class Week(NamedTuple):
    spend: float
    leads: int
    qualified: int
    advised: int
    used: int


Books = dict[str, list[Week]]
Advise = Callable[[Sequence[Question]], list[float | None]]


def campaigns() -> list[Campaign]:
    """Cheap leads tend to be worse leads, as in most real markets."""
    rng = Random(f"{SEED}-campaigns")
    found = []
    for number in range(1, CAMPAIGNS + 1):
        start = rng.choice([4000, 6000, 8000])
        price = rng.uniform(20, 65)
        quality = min(0.85, max(0.05, price / 80 - 0.12 + rng.gauss(0, 0.12)))
        name = f"campaign-{number:02}"
        found.append(Campaign(name, start, price, quality, rng.random() < 0.15))
    return found


def one_week(
    about: Campaign, week: int, budget: float, advised: int, used: int
) -> Week:
    """Twice the budget buys less than twice the leads. Both worlds share the luck."""
    rng = Random(f"{SEED}-{about.name}-{week}")
    price = about.price * (CHEAP_SEASON if week >= HISTORY else 1)
    mean = about.start / price * (budget / about.start) ** 0.8
    leads = max(0, round(mean + rng.gauss(0, 1) * math.sqrt(mean)))
    luck = rng.gauss(0, 1) * math.sqrt(leads * about.quality * (1 - about.quality))
    qualified = min(leads, max(0, round(leads * about.quality + luck)))
    return Week(budget, leads, qualified, advised, used)


def facts(about: Campaign, past: Sequence[Week]) -> dict[str, float]:
    """What the agent sees: four weeks of results, without what sales hasn't checked."""
    recent = past[-4:]
    checked = recent[: -(3 if about.slow_sales else 1)]
    return {
        "weekly_budget": past[-1].spend,
        "approved_cap": about.start * 2,
        "spend_last_4_weeks": sum(week.spend for week in recent),
        "leads": sum(week.leads for week in recent),
        "checked_by_sales": sum(week.leads for week in checked),
        "qualified": sum(week.qualified for week in checked),
        "target_cost_per_qualified_lead": TARGET,
    }


def play(books: Books, version: str, weeks: range, advise: Advise) -> Books:
    """Let one version suggest every budget. People follow about six in seven.

    They refuse anything above the cap, and keep each campaign at 30% of its first
    budget or more, so that no campaign disappears.
    """
    books = {name: list(weeks) for name, weeks in books.items()}
    for week in weeks:
        questions = [Question(version, facts(c, books[c.name])) for c in campaigns()]
        for about, wanted in zip(campaigns(), advise(questions), strict=True):
            budget = books[about.name][-1].spend
            follows = Random(f"{SEED}-{about.name}-{week}-people").random() < 6 / 7
            advised = used = 0
            if wanted is not None:
                advised = 1
                if follows and wanted <= about.start * 2:
                    used, budget = 1, round(max(wanted, about.start * 0.3))
            books[about.name].append(one_week(about, week, budget, advised, used))
    return books


def first_weeks() -> Books:
    return {
        about.name: [one_week(about, week, about.start, 0, 0) for week in range(-4, 0)]
        for about in campaigns()
    }


def both_worlds(advise: Advise) -> tuple[Books, Books]:
    history = play(first_weeks(), "v1", range(HISTORY), advise)
    trial = range(HISTORY, HISTORY + TRIAL)
    return play(history, "v1", trial, advise), play(history, "v3", trial, advise)


def cost(books: Books) -> float:
    weeks = [week for past in books.values() for week in past[-TRIAL:]]
    return sum(w.spend for w in weeks) / sum(w.qualified for w in weeks)


def write(path: Path, books: Books) -> None:
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(
            ["date", "unit", "spend", "qualified_leads", "advice", "advice_used"]
        )
        for number in range(max(len(past) for past in books.values()) - 4):
            day = FIRST_DAY + timedelta(days=7 * number + 6)
            for name, past in books.items():
                if number + 4 < len(past):
                    week = past[number + 4]
                    writer.writerow(
                        [day, name, week.spend, week.qualified, week.advised, week.used]
                    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--truth", action="store_true", help="print the true effect")
    parser.add_argument(
        "--pay", type=float, default=0, metavar="DOLLARS", help="the most to spend"
    )
    parser.add_argument("--claude", default="claude", help="path to Claude Code")
    args = parser.parse_args()
    whole = CAMPAIGNS * (HISTORY + 2 * TRIAL)
    saved = Answers(HERE / "replies/market.jsonl", args.pay, args.claude, whole)

    def advise(questions: Sequence[Question]) -> list[float | None]:
        return [budget_in(reply) for reply in saved.get(questions)]

    path, groups = HERE / "quality/business.csv", HERE / "quality/groups.csv"
    if not groups.exists():
        write(path, play(first_weeks(), "v1", range(HISTORY), advise))
        print("Saved fourteen weeks of history. Now plan the trial.")
        return
    with groups.open(encoding="utf-8") as file:
        group = {row["unit"]: row["group"] for row in csv.DictReader(file)}
    old, new = both_worlds(advise)
    write(path, {name: (new if group[name] == "agent" else old)[name] for name in old})
    print("Saved the history and the trial.")
    if args.truth:
        change = cost(new) / cost(old) - 1
        print(f"True effect of v3 in this market: {change:+.0%}")


if __name__ == "__main__":
    main()
