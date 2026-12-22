"""Run the real tool on invented agents whose true quality is known."""

import io
import json
import random
import tempfile
from collections import Counter
from collections.abc import Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor
from contextlib import redirect_stdout
from dataclasses import dataclass
from pathlib import Path

import quality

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


@dataclass(frozen=True)
class Agent:
    """The true chance of passing each case, and of breaking the limit in a run."""

    passes: Sequence[float]
    breaks: float = 0.0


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
        return "".join(
            f"c{case},{run},works,{int(rng.random() < agent.passes[case])}\n"
            f"c{case},{run},cap,{int(rng.random() >= agent.breaks)}\n"
            for case in cases
            for run in range(first, last + 1)
        )

    with tempfile.TemporaryDirectory() as place:
        folder = Path(place)
        (folder / "runs").mkdir()
        (folder / "goal.toml").write_text(GOAL)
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
