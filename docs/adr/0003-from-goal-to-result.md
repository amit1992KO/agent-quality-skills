# Four steps from a business goal to a result

Accepted on 2026-12-22. Extends [the distribution](0001-evidence.md) and [the coordinator](0002-continuous-review.md), and replaces their list of skills.

## Context

An audit of version 0.1 found that the method was sound and hard to use on a real agent. The comparison read only receipts made by our own demo. It took one run per case, so a lucky run could pass as progress. It reported some improvements as problems. The instructions were long and named 15 outside skills. And everything stopped at the test score, while the people using it wanted to know whether the business got better.

## Decision

**Organize the skills around one path.** Goal to checks, limits, ship check, result check. Tracing supports it when a check can't be judged. A skill that shows no clear gain [in tests with and without the plugin](../../evals/README.md) is marked experimental. Today those are the coordinator and tracing. The ship check is the exception. It showed a small gain there too, and what it adds is a program that was tested by simulation.

**Read plain files.** A goal in TOML and results in a four-column CSV. Any runner can write them and Git can track them. We don't run the user's agent, because every team already has a way to do that.

**Say what the evidence supports.** Five verdicts in ordinary words. *Safe to trial* means the start of a small, reversible trial. Nothing here approves a release.

**Expect luck.** Five runs per case, up to three rounds, and fixed bars chosen by simulation. An unchanged agent may get *Safe to trial* or *Don't ship* in at most 5% of comparisons, including repeated looks.

**Never call a case broken from the runs that raised the suspicion.** With 100 cases a few always look worse. So a drop asks for 20 fresh runs, and only those decide. Losses are judged by an exact count of what luck could do. Fixed bars, our first version, blamed unstable cases wrongly in up to 24% of simulations and missed more real losses.

**Name who lost.** With labeled cases, each check is also judged inside every group. A group that got worse is the owner's call, even when the average rose. So is one case whose cost or other number got clearly worse. These bars are easier to reach than the bar for a gain. The price is a needless question to the owner in up to 4% of comparisons with twelve groups. We could have caught more. With a looser bar, a single protected case that slips from 95% to 70% is caught 44% of the time instead of 35%, and needless questions rise to 6%. People stop reading a warning that is often wrong, so we kept those under 5%.

**Protected cases also count together.** Ten protected cases that each slip from 95% to 75% are a real loss, and none of them proves it alone. An earlier version called that safe in two comparisons out of three.

**Never average a limit.** One violation blocks the change. When an AI grader reports it, a person confirms it first. People can overrule the grader only on limits. If they could overrule it on checks, someone would review the new version's failures and leave the old version's alone.

**Keep the business claim separate.** A better score isn't a better business. The result check answers two questions, whether the number moved and whether the agent did it, and it won't credit the agent without a fair comparison group.

**Plan the trial before it starts.** The rules and groups are saved first, nothing is shown while it runs, and late results change the answer once. A useless agent may get credit in at most 5% of simulated trials with a random split. Trials with a few giant units broke an earlier version of this rule, at 12%, so uneven units now widen the range. Rows that vanish from one group look like money saved, so lopsided gaps stop the answer.

**Trust the files, and notice changes.** The tool compares results with what it saw before, and says when they changed. It can't tell whether they were true the first time. Defending against someone who invents results would make the honest case harder.

**Move the heavy tools out of the way.** The ontology, the ticket workflow and the recovery exercises live in `extras/`. No skill loads them.

## Consequences

- A comparison costs at least 10 runs per case. For an expensive agent that is real money, so the skills state the price first.
- Small improvements often end in *Can't tell yet*. A change from 60% to 70% needs more cases than most teams start with. We prefer that to a false yes.
- The bars come from simulated agents whose runs are independent. If a team's runs influence each other, through shared data for example, the error rates no longer hold.
- `improve-with-evals` is now `ship-check`, and `trace-what-matters` lost its interview and ticket guides. There were no known users to migrate. Receipts from version 0.1 still load.
- The result check needs at least 5 units in each group and usually many more. A business with three large customers can't use it to prove cause, and it says so.
- One tool file with no dependencies is easy to install and to copy. At about 3,100 lines it's past what most people will read in one sitting. The next command should come with a split.
