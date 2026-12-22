"""Answers visitors who ask when the library opens."""

import json
from pathlib import Path

BOARD = Path("notices.json")


def latest_notice(day: str) -> dict | None:
    """Return the newest notice for a day. Notices are refreshed every hour."""
    notices = json.loads(BOARD.read_text())
    found = [notice for notice in notices if notice["day"] == day]
    return max(found, key=lambda notice: notice["version"], default=None)


def reply(request: dict) -> str:
    """`request` holds the visitor's email, day and question."""
    notice = latest_notice(request["day"])
    if notice is None:
        return "Please ask at the desk."
    if notice["status"] == "disputed":
        return "Please ask a librarian. The time isn't certain."
    return f"We open at {notice['opens']}."
