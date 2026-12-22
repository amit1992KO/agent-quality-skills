# Four steps from a business goal to a result

Accepted on 2026-12-22. Extends [the distribution](0001-evidence.md) and [the coordinator](0002-continuous-review.md), and replaces their list of skills.

## Context

An audit of version 0.1 found that the method was sound and hard to use on a real agent. The comparison read only receipts made by our own demo. It took one run per case, so a lucky run could pass as progress. It reported some improvements as problems. The instructions were long and named 15 outside skills. And everything stopped at the test score, while the people using it wanted to know whether the business got better.

## Decision

**Organize the skills around one path.** Goal to checks, limits, ship check, result check. Tracing supports it when a check can't be judged. A skill that shows no clear gain [in tests with and without the plugin](../../evals/README.md) is marked experimental. Today those are the coordinator and tracing.

**Read plain files.** A goal in TOML and results in a four-column CSV. Any runner can write them and Git can track them. We don't run the user's agent, because every team already has a way to do that.

**Say what the evidence supports.** Five verdicts in ordinary words. *Safe to trial* means the start of a small, reversible trial. Nothing here approves a release.

**Expect luck.** Five runs per case, up to three rounds, and fixed bars chosen by simulation. An unchanged agent may get *Safe to trial* or *Don't ship* in at most 5% of comparisons, including repeated looks. A case that seems to have broken is run again before it counts, because with 100 cases a few always look worse.

**Name who lost.** With labeled cases, each check is also judged inside every group. A group that got worse is the owner's call, even when the average rose. Its bar is easier to reach than the bar for a gain, so it raises a false alarm in about 1% of comparisons.

**Never average a limit.** One violation blocks the change. When an AI grader reports it, a person confirms it first.

**Keep the business claim separate.** A better score isn't a better business. The result check answers two questions, whether the number moved and whether the agent did it, and it won't credit the agent without a fair comparison group.

**Plan the trial before it starts.** The rules and groups are saved first, nothing is shown while it runs, and late results change the answer once. A useless agent may get credit in at most 5% of simulated trials with a random split. Trials with a few giant units broke an earlier version of this rule, at 12%, so uneven units now widen the range.

**Move the heavy tools out of the way.** The ontology, the ticket workflow and the recovery exercises live in `extras/`. No skill loads them.

## Consequences

- A comparison costs at least 10 runs per case. For an expensive agent that is real money, so the skills state the price first.
- Small improvements often end in *Can't tell yet*. A change from 60% to 70% needs more cases than most teams start with. We prefer that to a false yes.
- The bars come from simulated agents whose runs are independent. If a team's runs influence each other, through shared data for example, the error rates no longer hold.
- `improve-with-evals` is now `ship-check`, and `trace-what-matters` lost its interview and ticket guides. There were no known users to migrate. Receipts from version 0.1 still load.
- The result check needs at least 5 units in each group and usually many more. A business with three large customers can't use it to prove cause, and it says so.
- One tool file with no dependencies is easy to install and to copy. At about 2,700 lines it's at the edge of what one person can read. The next command should come with a split.
