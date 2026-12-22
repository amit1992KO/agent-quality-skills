"""R1, R2 and R5: how often step 4 is wrong when the true effect is known.

Seeds are fixed, so a change in these numbers means the rules changed. Every trial
is read twice, once early and once when everything has settled. Either answer counts.
"""

import pytest

from tests.simulate_trials import World, credited, share, trials

pytestmark = pytest.mark.integration
SEASON = 0.8  # everyone gets 20% cheaper


def ever_credited(world: World, count: int) -> float:
    found = trials(world, count)
    return share(found, lambda looks: any(credited(look) for look in looks[1:]))


@pytest.mark.parametrize(
    "world",
    [
        World(season=SEASON),
        World(easier=4),
        World(units=16, easier=3, season=SEASON),
        World(sizes=1.5, season=SEASON),
        World(units=10, sizes=1.5, season=SEASON),
        World(ratio=False, sizes=1.5, season=SEASON),
    ],
    ids=["season", "easier mix", "small", "a few giants", "tiny", "no bottom"],
)
def test_r1_an_agent_that_did_nothing_is_rarely_credited(world: World) -> None:
    assert ever_credited(world, 300) <= 0.05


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
    assert ever_credited(World(uneven=0.6), 300) <= 0.05


def test_r5_a_change_of_the_stated_size_is_found_about_four_times_in_five() -> None:
    """The size is estimated from history alone, before anything is tried."""
    sizes = sorted(p[0]["detectable"] for p in trials(World(), 100))
    stated = sizes[len(sizes) // 2]
    found = trials(World(effect=1 - stated), 200, seed=1000)
    assert 0.7 <= share(found, lambda looks: credited(looks[2])) <= 0.92
