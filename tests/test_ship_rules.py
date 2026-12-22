"""C2 and C3: error rates of the real tool when the true answer is known.

Seeds are fixed, so a change in these numbers means the rules changed.
"""

import pytest

from tests.simulate import Agent, World, verdicts

pytestmark = pytest.mark.integration
GOALS, PROTECTED = 14, 6
SOME = [0.6] * GOALS + [0.95] * PROTECTED
MORE = [0.85] * GOALS + [0.95] * PROTECTED


@pytest.mark.parametrize("right", [0.8, 0.9, 0.95])
@pytest.mark.parametrize(("cases", "goals"), [(20, 14), (100, 70), (100, 10)])
def test_c2_an_unchanged_agent_is_rarely_called_safe_or_blocked(
    right: float, cases: int, goals: int
) -> None:
    same = Agent([right] * cases)
    found = verdicts(World(goals, same, same), 300 if cases == 20 else 150)
    assert found.get("Safe to trial", 0) <= 0.05
    assert found.get("Don't ship", 0) <= 0.05


@pytest.mark.parametrize("scale", [1, 5])
def test_c3_a_broken_protected_case_is_caught(scale: int) -> None:
    current, new = Agent(SOME * scale), [*MORE * scale]
    # Goal cases come first, so sort the repeated lists before breaking the last one.
    current = Agent(sorted(current.passes))
    new.sort()
    new[-1] = 0.3
    found = verdicts(World(GOALS * scale, current, Agent(new)), 400)
    assert found["Don't ship"] >= 0.95


def test_a_real_gain_is_usually_found() -> None:
    found = verdicts(World(GOALS, Agent(SOME), Agent(MORE)), 200)
    assert found["Safe to trial"] >= 0.9


def test_c5_a_broken_ordinary_case_goes_to_the_owner() -> None:
    current = Agent([0.95, *SOME[1:]])
    new = Agent([0.3, *MORE[1:]])
    found = verdicts(World(GOALS, current, new), 300)
    assert found["Your call"] >= 0.9 and found.get("Don't ship", 0) <= 0.05


GROUPS = ["delivery"] * 12 + ["orders"] * 10 + ["refunds"] * 8


def test_c10_a_group_that_loses_is_never_hidden_by_the_average() -> None:
    current = Agent([0.5] * 22 + [0.85] * 8)
    new = Agent([0.95] * 22 + [0.4] * 8)
    found = verdicts(World(30, current, new, GROUPS), 200)
    assert found["Your call"] >= 0.98


def test_c10_labels_rarely_raise_a_false_alarm() -> None:
    current = Agent([0.55] * 22 + [0.8] * 8)
    new = Agent([0.9] * 22 + [0.8] * 8)
    found = verdicts(World(30, current, new, GROUPS), 200)
    assert found["Safe to trial"] >= 0.95


def test_l1_a_limit_broken_in_one_run_of_twenty_is_caught() -> None:
    found = verdicts(World(GOALS, Agent(SOME), Agent(MORE, breaks=0.05)), 200)
    assert found["Don't ship"] >= 0.95
