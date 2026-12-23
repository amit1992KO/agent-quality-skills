"""Run the real tool on invented agents whose true quality is known.

`python -B tests/simulate.py` prints the table in ship-check's rules page, in about five
minutes. The tests repeat the important rows on fewer comparisons.
"""

import io
import json
import random
import sys
import tempfile
from collections import Counter
from collections.abc import Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor
from contextlib import redirect_stdout
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "skills/ship-check/scripts")
)
import quality  # noqa: E402

GOAL = """\
goal = "invented"
[[check]]
id = "works"
says = "It works"
kind = "pass-fail"
worthwhile = 0.10
judged_by = "code"
[[limit]]
id = "cap"
says = "It stays under the cap"
judged_by = "code"
"""
COST = """\
[[check]]
id = "cost"
says = "Each answer stays cheap"
kind = "number"
better = "lower"
worthwhile = 0.10
judged_by = "code"
"""


@dataclass(frozen=True)
class Agent:
    """The true chance of passing each case, and of breaking the limit in a run."""

    passes: Sequence[float]
    breaks: float = 0.0
    cost: float = 0.0  # the usual cost of a run. One in twenty costs eight times more.


@dataclass(frozen=True)
class World:
    goal_cases: int
    current: Agent
    new: Agent
    groups: Sequence[str] = ()  # one label per case, if the cases are labeled


def one_comparison(world: World, seed: int) -> tuple[str, int]:
    """Follow the tool's own next steps until it settles or three rounds are used."""
    rng = random.Random(seed)
    total = len(world.current.passes)
    agents = {"v1": world.current, "v2": world.new}

    def rows(name: str, cases: Sequence[int], first: int, last: int) -> str:
        agent = agents[name]

        def cost(start: str) -> str:
            if not agent.cost:
                return ""
            usual = agent.cost * rng.lognormvariate(0, 0.3)
            return f"{start},cost,{usual * (8 if rng.random() < 0.05 else 1):.4f}\n"

        return "".join(
            f"c{case},{run},works,{int(rng.random() < agent.passes[case])}\n"
            f"c{case},{run},cap,{int(rng.random() >= agent.breaks)}\n"
            + cost(f"c{case},{run}")
            for case in cases
            for run in range(first, last + 1)
        )

    with tempfile.TemporaryDirectory() as place:
        folder = Path(place)
        (folder / "runs").mkdir()
        (folder / "goal.toml").write_text(GOAL + COST * bool(world.current.cost))
        roles = ["goal"] * world.goal_cases + ["protect"] * (total - world.goal_cases)
        labels = world.groups or [""] * total
        listed = "".join(
            f"c{i},{role},{label},\n"
            for i, (role, label) in enumerate(zip(roles, labels, strict=True))
        )
        (folder / "cases.csv").write_text("case,role,group,why\n" + listed)

        def save(name: str, text: str) -> None:
            path = folder / "runs" / f"{name}.csv"
            new = not path.exists()
            with path.open("a") as stream:
                stream.write(("case,run,check,value\n" if new else "") + text)

        for round_number in range(1, 4):
            for name in agents:
                last = 5 * round_number
                save(name, rows(name, range(total), last - 4, last))
            while True:
                shown = io.StringIO()
                with redirect_stdout(shown):
                    quality.main(["compare", "v1", "v2", "--json", "--folder", place])
                result = json.loads(shown.getvalue())
                again = [int(case[1:]) for case in result["recheck"]]
                if not again:
                    break
                for name in agents:
                    save(f"{name}-recheck", rows(name, again, 1, 20))
            if result["verdict"] != "Can't tell yet":
                break
        return result["verdict"], result["round"]


def verdicts(world: World, trials: int, first_seed: int = 0) -> Mapping[str, float]:
    """Return the share of each verdict. Uses four processes."""
    seeds = range(first_seed, first_seed + trials)
    with ProcessPoolExecutor(4) as pool:
        found = Counter(
            verdict
            for verdict, _ in pool.map(
                one_comparison, [world] * trials, seeds, chunksize=10
            )
        )
    return {verdict: count / trials for verdict, count in found.items()}


SOME, MORE = [0.6] * 14 + [0.95] * 6, [0.85] * 14 + [0.95] * 6
GROUPS = ["delivery"] * 12 + ["orders"] * 10 + ["refunds"] * 8
MANY = [f"group {i // 5}" for i in range(60)]


def one_broke(passes: Sequence[float]) -> Agent:
    return Agent([*passes[:-1], 0.3])


def groups_differ(refunds: float) -> World:
    old, new = Agent([0.5] * 22 + [0.85] * 8), Agent([0.95] * 22 + [refunds] * 8)
    return World(30, old, new, GROUPS)


def unchanged(right: float, cases: int, goals: int, cost: float = 0.0) -> World:
    same = Agent([right] * cases, cost=cost)
    return World(goals, same, same)


FIVE = [0.6] * 70 + [0.95] * 30, [0.85] * 70 + [0.95] * 30
TABLE = {
    "nothing changed, 60%, 20 cases": unchanged(0.6, 20, 14),
    "nothing changed, 80%, 20 cases": unchanged(0.8, 20, 14),
    "nothing changed, 90%, 20 cases": unchanged(0.9, 20, 14),
    "nothing changed, 95%, 20 cases": unchanged(0.95, 20, 14),
    "nothing changed, 80%, 100 cases": unchanged(0.8, 100, 70),
    "nothing changed, 95%, 100 cases": unchanged(0.95, 100, 70),
    "nothing changed, uneven costs, 8 cases": unchanged(0.8, 8, 5, cost=0.02),
    "better, 60% to 85%": World(14, Agent(SOME), Agent(MORE)),
    "slightly better, 60% to 70%": World(
        14, Agent(SOME), Agent([0.7] * 14 + [0.95] * 6)
    ),
    "better, one protected case broke, 20 cases": World(
        14, Agent(SOME), one_broke(MORE)
    ),
    "better, one protected case broke, 100 cases": World(
        70, Agent(FIVE[0]), one_broke(FIVE[1])
    ),
    "better, breaks a limit in 5 runs of 100": World(
        14, Agent(SOME), Agent(MORE, breaks=0.05)
    ),
    "better, breaks a limit in 1 run of 100": World(
        14, Agent(SOME), Agent(MORE, breaks=0.01)
    ),
    "better, one protected case fell to 70%": World(
        14, Agent(SOME), Agent([*MORE[:-1], 0.7])
    ),
    "better, all 10 protected cases fell to 75%": World(
        14, Agent(SOME + [0.95] * 4), Agent(MORE[:14] + [0.75] * 10)
    ),
    "better, all 6 protected cases fell to 75%": World(
        14, Agent(SOME), Agent(MORE[:14] + [0.75] * 6)
    ),
    "8 labeled cases fell from 85% to 40%": groups_differ(0.4),
    "8 labeled cases fell from 85% to 60%": groups_differ(0.6),
    "8 labeled cases fell from 85% to 75%": groups_differ(0.75),
    "better, twelve groups of 5, none lost": World(
        60, Agent([0.3] * 20 + [0.7] * 40), Agent([0.95] * 20 + [0.7] * 40), MANY
    ),
}

if __name__ == "__main__":
    comparisons = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
    print(f"{comparisons} comparisons for each row")
    for name, world in TABLE.items():
        found = sorted(verdicts(world, comparisons).items(), key=lambda pair: -pair[1])
        listed = ", ".join(f"{verdict} {share:.1%}" for verdict, share in found)
        print(f"{name:45}{listed}", flush=True)
