"""The media-buying example, replayed offline from the model's saved replies."""

import csv
import json
import shutil
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

import pytest

pytestmark = pytest.mark.integration

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples/media-buying"
TOOL = ROOT / "skills/ship-check/scripts/quality.py"
sys.path.insert(0, str(EXAMPLE))


def run(*command: str, cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", *command],
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=60,
    )


@pytest.fixture
def copy(tmp_path: Path) -> Path:
    skip = shutil.ignore_patterns("__pycache__")
    return shutil.copytree(EXAMPLE, tmp_path / "example", ignore=skip)


@pytest.mark.parametrize("version", ["v1", "v2", "v3"])
def test_the_grades_follow_from_the_saved_replies(copy: Path, version: str) -> None:
    for extra in ([], ["--recheck", "both-bad"]):
        name = f"quality/runs/{version}{'-recheck' if extra else ''}.csv"
        (copy / name).unlink()
        done = run("try_cases.py", version, *extra, "--claude", "none", cwd=copy)
        assert done.returncode == 0, done.stderr
        assert (copy / name).read_text() == (EXAMPLE / name).read_text()


def test_new_answers_state_the_price_and_wait(copy: Path) -> None:
    (copy / "replies/v3.jsonl").unlink()
    done = run("try_cases.py", "v3", "--claude", "none", cwd=copy)
    assert done.returncode == 1
    assert "110 new answers" in done.stderr and "Add --pay" in done.stderr


FAKE = """\
#!{python}
import json, sys
connectors = "--strict-mcp-config" not in sys.argv
if {broken}:
    sys.exit("You've hit your limit")
answer = {{"weekly_budget": 5000, "why": "invented"}}
cost = 0.46 if connectors else 0.001
print(json.dumps({{"result": json.dumps(answer), "total_cost_usd": cost}}))
"""


def fake_claude(folder: Path, broken: bool = False) -> str:
    path = folder / "claude"
    path.write_text(FAKE.format(python=sys.executable, broken=broken))
    path.chmod(0o755)
    return str(path)


@pytest.fixture
def new_market(copy: Path) -> Path:
    for name in ("replies/market.jsonl", "quality/groups.csv", "quality/business.csv"):
        (copy / name).unlink(missing_ok=True)
    return copy


def test_spending_stops_at_the_limit_and_keeps_what_was_paid_for(
    new_market: Path,
) -> None:
    """One answer once cost 1,000 times more, for tools it never used."""
    copy, claude = new_market, fake_claude(new_market)
    done = run("market.py", "--pay", "0.05", "--claude", claude, cwd=copy)
    assert done.returncode == 1 and "Stopped after $0.0" in done.stderr
    saved = len((copy / "replies/market.jsonl").read_text().splitlines())
    assert 50 <= saved <= 58  # eight are asked at once
    assert not (copy / "quality/business.csv").exists()
    again = run("market.py", "--pay", "0.02", "--claude", claude, cwd=copy)
    assert again.returncode == 1
    total = len((copy / "replies/market.jsonl").read_text().splitlines())
    assert saved + 20 <= total <= saved + 28


def test_failed_answers_stop_the_market(new_market: Path) -> None:
    """Without this, an agent that is offline looks like one that gives no advice."""
    copy, claude = new_market, fake_claude(new_market, broken=True)
    done = run("market.py", "--pay", "1", "--claude", claude, cwd=copy)
    assert done.returncode == 1 and "120 answers failed" in done.stderr
    assert not (copy / "quality/business.csv").exists()


@pytest.mark.parametrize("pair", ["v1 v2", "v1 v3", "v2 v3"])
def test_the_page_shows_the_real_verdict(copy: Path, pair: str) -> None:
    done = run(str(TOOL), "compare", *pair.split(), "--json", cwd=copy)
    found = json.loads(done.stdout)
    old, new = pair.split()
    page = (EXAMPLE / "README.md").read_text(encoding="utf-8")
    (row,) = [x for x in page.splitlines() if x.startswith(f"| `{old}` to `{new}` |")]
    _, _, before, after, verdict, _ = (cell.strip() for cell in row.split("|"))
    (check,) = found["checks"]
    assert before == "{} of {}".format(*check["current"])
    assert after == "{} of {}".format(*check["new"])
    assert verdict.replace("*", "").split(",")[0] == found["verdict"]


def test_the_page_shows_the_real_fresh_runs(copy: Path) -> None:
    page = (EXAMPLE / "README.md").read_text(encoding="utf-8")
    counts = []
    for version in ("v1", "v2", "v3"):
        with (copy / f"quality/runs/{version}-recheck.csv").open() as stream:
            rows = [r for r in csv.DictReader(stream) if r["check"] == "right-move"]
        assert len(rows) == 20 and {r["case"] for r in rows} == {"both-bad"}
        counts.append(sum(int(row["value"]) for row in rows))
    assert (
        " | ".join(["| Right on `both-bad`, in 20 fresh runs", *map(str, counts)])
        in page
    )


def test_the_right_answers_follow_the_owners_rule() -> None:
    """The rule v3 is given, worked out by code from the same numbers."""
    for name, about in json.loads((EXAMPLE / "campaigns.json").read_text()).items():
        seen = about["facts"]
        price = seen["spend_last_4_weeks"] / seen["leads"]
        cost = price * seen["checked_by_sales"] / seen["qualified"]
        against = cost / seen["target_cost_per_qualified_lead"]
        full = seen["weekly_budget"] >= seen["approved_cap"]
        if seen["checked_by_sales"] < seen["leads"] / 2 or 0.9 < against < 1.1:
            right = "keep"
        elif against >= 1.1:
            right = "cut"
        else:
            right = "keep" if full else "raise"
        assert about["right"] == right, name


def test_the_market_gives_no_version_a_head_start() -> None:
    """An agent that copies v1 has no effect, so the market itself adds none."""
    import market

    def keep(questions: Sequence[market.Question]) -> list[float | None]:
        return [question.facts["weekly_budget"] for question in questions]

    old, new = market.both_worlds(keep)
    assert old == new


def test_the_trial_replays_from_the_saved_replies(copy: Path) -> None:
    (copy / "quality/business.csv").unlink()
    done = run("market.py", "--truth", "--claude", "none", cwd=copy)
    assert done.returncode == 0, done.stderr
    for name in ("business.csv", "groups.csv"):
        saved = (EXAMPLE / "quality" / name).read_text()
        assert (copy / "quality" / name).read_text() == saved
    truth = done.stdout.split("market: ")[1].strip()
    page = (EXAMPLE / "README.md").read_text(encoding="utf-8")
    assert f"**{truth.replace('-', '−')}**" in page


def test_the_page_shows_the_real_trial_result(copy: Path) -> None:
    for path in (copy / "quality/decisions").glob("*-result-*.json"):
        path.unlink()
    done = run(str(TOOL), "result", "--today", "2027-03-08", cwd=copy)
    page = (EXAMPLE / "README.md").read_text(encoding="utf-8")
    assert done.stdout.strip() and done.stdout.strip() in page
