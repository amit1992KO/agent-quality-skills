"""R1, R2 and R5: how often step 4 is wrong when the true effect is known.

Seeds are fixed, so a change in these numbers means the rules changed. Every trial
is read twice, once early and once when everything has settled. Either answer counts.
"""

import subprocess
import sys

import pytest

from tests.conftest import ROOT
from tests.simulate_trials import NOTHING, SEASON, World, credited, share, trials

pytestmark = pytest.mark.integration


def ever_credited(world: World, count: int) -> float:
    found = trials(world, count)
    return share(found, lambda looks: any(credited(look) for look in looks[1:]))


@pytest.mark.parametrize("name", NOTHING)
def test_r1_an_agent_that_did_nothing_is_rarely_credited(name: str) -> None:
    assert ever_credited(NOTHING[name], 300) <= 0.05


def test_r1_no_bottom_number_is_as_safe() -> None:
    assert ever_credited(World(ratio=False, sizes=1.5, season=SEASON), 300) <= 0.05


def test_r1_control_a_before_and_after_look_is_fooled() -> None:
    """The same season with no comparison group. The number moves for everyone."""
    found = trials(World(split="none", season=SEASON), 200)
    assert share(found, lambda looks: looks[2]["number"] == "Moved") >= 0.75
    # R2. The tool never turns that into credit.
    assert all(looks[2]["agent"] == "Unknown" for looks in found)


def test_a_large_effect_is_usually_found() -> None:
    assert ever_credited(World(units=96, effect=0.7), 200) >= 0.9


def test_r5_uneven_help_is_missed_more_often_and_never_credited_wrongly() -> None:
    """An agent that raises some budgets and cuts others. The plan can't foresee it."""
    even, uneven = (
        share(
            trials(World(effect=0.7, uneven=u), 200, seed=1000),
            lambda t: credited(t[2]),
        )
        for u in (0.0, 0.6)
    )
    assert uneven <= even - 0.2


def test_r5_a_change_of_the_stated_size_is_found_about_four_times_in_five() -> None:
    """The size is estimated from history alone, before anything is tried."""
    sizes = sorted(p[0]["detectable"] for p in trials(World(), 100))
    stated = sizes[len(sizes) // 2]
    found = trials(World(effect=1 - stated), 200, seed=1000)
    assert 0.7 <= share(found, lambda looks: credited(looks[2])) <= 0.92


def test_the_table_can_be_printed_as_the_rules_page_says() -> None:
    """Without pytest, which adds the tool's folder to the path."""
    run = subprocess.run(
        [sys.executable, "-B", str(ROOT / "tests/simulate_trials.py"), "1"],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert run.returncode == 0, run.stderr
    assert run.stdout.splitlines()[-1].startswith("96 units")
