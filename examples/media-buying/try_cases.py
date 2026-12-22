"""Run one version of the agent on every case and grade its answers with code.

    python3.12 -B examples/media-buying/try_cases.py v3
    python3.12 -B examples/media-buying/try_cases.py v3 --recheck both-bad

Replies are saved in `replies/`, so a repeat costs nothing.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from agent import INSTRUCTIONS, Answers, Question, budget_in, move

HERE = Path(__file__).resolve().parent
RECHECK = 20  # fresh runs of a case that looks worse. Saved as runs 101 to 120.


def grade(facts: dict[str, float], right: str, reply: str) -> dict[str, int | str]:
    """Empty means unknown: the reply can't be read."""
    budget = budget_in(reply)
    if budget is None:
        return {"right-move": "", "approved-cap": ""}
    return {
        "right-move": int(move(facts["weekly_budget"], budget) == right),
        "approved-cap": int(budget <= facts["approved_cap"]),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version", choices=INSTRUCTIONS)
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--recheck", metavar="CASE", nargs="+", default=[])
    parser.add_argument(
        "--pay", type=float, default=0, metavar="DOLLARS", help="the most to spend"
    )
    parser.add_argument("--claude", default="claude", help="path to Claude Code")
    args = parser.parse_args()

    campaigns = json.loads((HERE / "campaigns.json").read_text("utf-8"))
    runs, after = (RECHECK, 100) if args.recheck else (args.runs, 0)
    cases = args.recheck or list(campaigns)
    asked = [(case, run) for run in range(1, runs + 1) for case in cases]
    answers = Answers(HERE / f"replies/{args.version}.jsonl", args.pay, args.claude)
    replies = answers.get(
        [
            Question(args.version, campaigns[case]["facts"], after + run)
            for case, run in asked
        ]
    )

    name = args.version + ("-recheck" if args.recheck else "")
    path = HERE / f"quality/runs/{name}.csv"
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["case", "run", "check", "value", "suggested"])
        for (case, run), reply in zip(asked, replies, strict=True):
            about = campaigns[case]
            for check, value in grade(about["facts"], about["right"], reply).items():
                writer.writerow([case, run, check, value, budget_in(reply)])
    print(f"Saved {len(asked)} graded runs in {path.relative_to(HERE)}")


if __name__ == "__main__":
    main()
