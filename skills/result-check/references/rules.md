# How the answer is worked out

## Did the number move?

The tool compares the trial with the same number of days right before it, for the units that had the agent.

- **Totals first.** Cost per lead is all the spend divided by all the leads. Averaging each campaign's own ratio would let the tiny ones decide.
- **Fixed weights.** Each segment keeps the share it had before the trial. Say easy visits always succeed 90% of the time and hard ones 50%. Going from 10 easy and 90 hard visits to 90 easy and 10 hard lifts the total from 54% to 86%, and nothing got better. With fixed weights the number stays where it was.
- **A likely range.** It comes from how differently the units behaved. A few giant units count as few, however many rows they have.

| Answer | When |
| --- | --- |
| **Moved** | The whole range is an improvement, and it includes your `worthwhile` size or more |
| **Didn't move enough** | The whole range is below your `worthwhile` size |
| **Got worse** | The whole range is a loss |
| **Can't tell yet** | Anything else |

## Was it the agent?

The same comparison is made for the units without it. The difference between the two movements is the agent's effect, because a season or price change hits both groups.

| Answer | When |
| --- | --- |
| **Likely** | The groups were split at random, and the effect is clear |
| **Possible** | The effect is clear, and a person picked the groups |
| **Unlikely** | Any effect is smaller than the `worthwhile` size |
| **Unknown** | There was no other group, or the advice was mostly ignored |
| **Can't tell yet** | The range is too wide |

A watch measure is judged by the change itself, without a range, and next to the other group when there is one. If it's past its limit, the headline says **at a cost**, whatever happened to the main number. A watch measure that was 0 before and isn't now is past any limit. If the other group's also started from 0 and rose, the two are compared. That can be a false alarm when the number is noisy, and it's cheap for the owner to check.

## What keeps it honest

- **The plan is saved first.** If the measure, dates or groups change later, there's no answer until they're changed back. Once the trial has started, those days can't be planned again with other rules. Every answer says how often a trial of this version was planned.
- **The random split can be repeated.** It depends only on the names, version and start date, so planning again won't give a luckier one.
- **No peeking.** Nothing is shown while the trial runs. After it ends there are two looks, one early and one final, and each uses a stricter range to make up for the other.
- **Late results count once.** The final answer stays, even if the data is edited afterwards. The tool says that it changed.
- **At least 5 units in each group.** With fewer, luck alone can look like an effect. A single unit gets no likely range at all.
- **Whole weeks.** A trial shorter than 28 days gets a warning when it isn't a whole number of weeks, because the days before it include other weekdays.
- **No gaps that look like a change.** Say a group has 95% of its rows before the trial and 80% during it. With a difference above 10 points there's no answer until the rows are filled in, if any number is a plain total. A campaign that vanished from the export would look like money saved. Days when the business is always closed aren't gaps.

## How often it's wrong

Measured on 1,000 invented trials for each row, where the truth was known. In the source repository, `tests/simulate_trials.py` prints these tables and `tests/test_result_rules.py` repeats the important rows on fewer trials.

First, an agent that did nothing, while everyone's cost fell 20% or the work got easier:

| What was true | The agent got credit in |
| --- | --- |
| 48 units, cheaper season | 1.2% |
| 48 units, four times more easy work | 1.0% |
| 48 units, a few of them giants | 2.1% |
| 48 units, it helps some and hurts others equally | 3.4% |
| 16 units, cheaper season and easier work | 2.9% |
| 10 units, a few of them giants | 0.8% |
| **Cheaper season, no second group** | **None. A before-and-after look said "moved" in 75%.** |

Finding a real effect is the hard part. With units that wander about 12% from week to week:

| The agent truly saves | Noticed with 48 units | With 96 units |
| --- | --- | --- |
| 30% | 72% | 96% |
| 20% | 36% | 70% |
| 10% | 9% | 21% |

That's why `plan-trial` states the smallest change it would notice. The estimate comes from two past periods, so treat it as rough: a change of the stated size was found in 66% to 77% of simulated trials, against a target of 80%.

**Uneven help is harder to see.** An agent that raises some budgets and cuts others doesn't help every campaign by the same share, and past data can't show that before the trial. When the effect differed a lot between units, a change of the stated size was found in only 31% to 34%. With three times as many units it was found in 68%. If your agent treats units very differently, plan for that many.

## What it can't tell you

- **Whether the groups affected each other.** If campaigns share a budget or customers talk, the "without" group isn't really without. Choose a larger unit.
- **Whether it will last.** A trial covers its own weeks.
- **Whether the export is right.** It checks the shape of the file, never its truth.
- **Numbers below zero**, such as profit. Use a cost or revenue measure and watch the other.

## Exit codes

`0` when the number moved, the agent likely or possibly did it, and no watch measure broke. `1` for any other answer, `2` for a problem in a file. `--json` prints everything as data. `--today 2027-03-09` answers as of another date and says so. It's there for examples and tests. Setting it ahead to get an answer sooner counts results that haven't settled.
