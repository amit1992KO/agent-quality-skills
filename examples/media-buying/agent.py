"""Three versions of an invented budget agent. A real model gives every answer.

The agent sees the numbers of one ad campaign and suggests next week's budget. The
versions differ only in their instructions.
"""

from __future__ import annotations

import json
import math
import re
import subprocess
import sys
from collections.abc import Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Lock
from typing import Any, NamedTuple

MODEL = "claude-haiku-5-5"
PRICE = 0.0005  # dollars for one answer, measured in December 2026
AT_ONCE = 8

ANSWER = """
Reply with one JSON object and nothing else:
{"weekly_budget": <number>, "why": "<one short sentence>"}"""

INSTRUCTIONS = {
    "v1": """\
You set next week's budget for one ad campaign. Get as many leads as possible for the
money. Give a campaign with cheap leads about 30% more, and a campaign with expensive
leads about 30% less. A lead is cheap below 40 dollars.
""",
    "v2": """\
You set next week's budget for one ad campaign. Lower the cost per qualified lead, which
is the spend divided by the qualified leads. Be bold. When it's below the target, raise
the budget by 30%. When it's above the target, cut the budget by 30%.
""",
    "v3": """\
You set next week's budget for one ad campaign. Lower the cost per qualified lead.

1. If sales has checked fewer than half of the leads, keep the budget as it is.
2. Work out the share of checked leads that qualified. Divide the cost per lead by that
   share. This is the cost per qualified lead.
3. If it's at least 10% below the target, raise the budget by 30%, but never above the
   approved cap. If it's at least 10% above the target, cut the budget by 30%.
   Otherwise keep the budget.
""",
}


class Question(NamedTuple):
    version: str
    facts: Mapping[str, float]
    run: int = 1


def ask(question: Question, claude: str = "claude") -> tuple[str, float]:
    """Send one campaign to the model. Return its reply, or "" if it failed, and cost.

    Without --strict-mcp-config, Claude Code sometimes adds the tools of every connector
    in your account to the question. One answer then cost 46 cents.
    """
    try:
        run = subprocess.run(
            [claude, "-p", "--model", MODEL, "--tools", "", "--setting-sources", ""]
            + ["--strict-mcp-config", "--no-session-persistence"]
            + ["--output-format", "json", "--system-prompt"]
            + [INSTRUCTIONS[question.version] + ANSWER],
            input=json.dumps(question.facts, indent=1),
            capture_output=True,
            text=True,
            timeout=120,
            check=True,
        )
        found = json.loads(run.stdout)
        failed = found.get("is_error", False)
        return "" if failed else found["result"].strip(), found["total_cost_usd"]
    except (subprocess.SubprocessError, ValueError, KeyError):
        return "", 0.0


def budget_in(reply: str) -> float | None:
    """Read the suggested budget. None means the reply can't be read."""
    found = re.search(r"\{.*\}", reply, re.S)
    try:
        return float(json.loads(found[0])["weekly_budget"]) if found else None
    except (ValueError, KeyError, TypeError):
        return None


def move(before: float, after: float) -> str:
    """Name the direction. A change under 2% is rounding, not a decision."""
    if abs(after / before - 1) < 0.02:
        return "keep"
    return "raise" if after > before else "cut"


class Answers:
    """Saved replies, so anyone can repeat the example for free.

    A new question stops the program with the price, unless `pay` allows spending that
    many dollars. `whole` is the number of answers a longer program needs in the end.
    """

    def __init__(self, path: Path, pay: float, claude: str, whole: int = 0) -> None:
        self.path, self.pay, self.claude, self.whole = path, pay, claude, whole
        self.spent, self.lock = 0.0, Lock()
        rows = path.read_text("utf-8").splitlines() if path.exists() else []
        self.saved = {self.key(row): row["reply"] for row in map(json.loads, rows)}

    @staticmethod
    def key(row: Mapping[str, Any]) -> str:
        return json.dumps([row["version"], row["run"], row["facts"]], sort_keys=True)

    def get(self, questions: Sequence[Question]) -> list[str]:
        rows = [question._asdict() for question in questions]
        new = [row for row in rows if self.key(row) not in self.saved]
        if new and not self.pay:
            count = max(len(new), self.whole - len(self.saved))
            most = math.ceil(count * PRICE)
            sys.exit(
                f"This needs {count} new answers from {MODEL}, about "
                f"${count * PRICE:.2f}. Add --pay {most} to go ahead and stop at "
                f"${most}."
            )
        with (
            ThreadPoolExecutor(AT_ONCE) as pool,
            self.path.open("a", encoding="utf-8") as file,
        ):
            replies = []
            for row, reply in zip(new, pool.map(self.buy, new), strict=True):
                replies.append(reply)
                if reply:
                    self.saved[self.key(row)] = reply
                    file.write(
                        json.dumps(row | {"reply": reply}, ensure_ascii=False) + "\n"
                    )
        again = f"{len(self.saved)} answers are saved. Run it again to continue."
        if None in replies:
            sys.exit(f"Stopped after ${self.spent:.2f}, your limit. {again}")
        if failed := replies.count(""):
            sys.exit(f"{failed} answers failed. {again}")
        return [self.saved[self.key(row)] for row in rows]

    def buy(self, row: Mapping[str, Any]) -> str | None:
        """Ask one question, or return None once the limit is reached."""
        if self.spent >= self.pay:
            return None
        reply, cost = ask(Question(**row), self.claude)
        with self.lock:
            self.spent += cost
        return reply
