# Agent Quality Skills

**Turn a business goal into agent tests, ship changes safely, then check whether the goal moved.**

[![License MIT](https://img.shields.io/badge/license-MIT-3454A4)](LICENSE)
[![CI](https://github.com/amit1992KO/agent-quality-skills/actions/workflows/ci.yml/badge.svg)](https://github.com/amit1992KO/agent-quality-skills/actions/workflows/ci.yml)

Your agent's score went from 14 to 17 out of 20. Is that progress, or luck? Did something that worked yesterday break? And will it help the business at all?

These skills teach Claude Code and Codex to answer that with you, in plain words. They work with the test runner you already have.

## Same score. Different decision.

A library assistant sends too many visitors to the desk. Two changes make it answer all the routine questions itself.

| Change | Routine questions | When staff still dispute the opening time | Verdict |
| --- | :---: | --- | --- |
| Trust every notice | 3 of 3 | Tells the visitor 10:00 anyway | **Don't ship** |
| Trust published notices | 3 of 3 | Asks a librarian | **Safe to trial** |

The average can't tell these two apart. See it for yourself, with Python 3.12 and nothing else:

```sh
git clone https://github.com/amit1992KO/agent-quality-skills.git
cd agent-quality-skills
python3.12 -I -B examples/library/demo.py
```

## Install

**Claude Code**

```text
/plugin marketplace add amit1992KO/agent-quality-skills
/plugin install agent-quality@agent-quality-skills
```

**Codex**

```sh
codex plugin marketplace add amit1992KO/agent-quality-skills
codex plugin add agent-quality@agent-quality-skills
```

Codex may show the model only the names of your skills. To be sure one is used, name it in your request, for example `$result-check`.

The skills use Python 3.11 or newer. Goals, results and decisions stay in a `quality/` folder in your project. If you have no test runner, they add a small script that runs your agent. Removing the plugin leaves all of it alone.

<details>
<summary>Copy the skills into one project instead</summary>

```sh
python3.12 install.py --agent claude --project ../your-project   # into .claude/skills/
python3.12 install.py --agent codex --project ../your-project    # into .agents/skills/
```

The installer stops if any of the skills is already there. To upgrade, move the old folders out first.

</details>

## Start here

Open your project, start a new session and say one of these:

**You have results for two versions of your agent.**

> Here are the test results for the old and new version of my agent. Is the new one safe to ship?

**You have a goal and no tests.**

> I want cheaper qualified leads. My agent suggests budget changes. Help me turn that into tests. Ask me one question at a time.

## The four steps

| Step | You decide | You get | Skill |
| --- | --- | --- | --- |
| 1. **Goal to checks** | What should move, and what must stay healthy | A short list of things the agent must do, each with a good and a bad example | [goal-to-checks](skills/goal-to-checks/SKILL.md) |
| 2. **Limits** | What must never happen, even in a good month | Rules that block a change after one violation | [goal-to-checks](skills/goal-to-checks/SKILL.md) |
| 3. **Ship check** | How big a gain is worth shipping | One of five verdicts, with the cases behind it | [build-evals](skills/build-evals/SKILL.md), then [ship-check](skills/ship-check/SKILL.md) |
| 4. **Result check** | Who gets the new version first | Whether the number moved, and whether the agent did it | [result-check](skills/result-check/SKILL.md) |

Two more skills help along the way. [trace-what-matters](skills/trace-what-matters/SKILL.md) records what the agent saw when nobody can explain a decision. [continuous-improvement](skills/continuous-improvement/SKILL.md) picks what to work on next. Both are experimental, because our tests show little or no gain from them yet.

## What a verdict looks like

```text
DON'T SHIP   regular -> guess

Limit broken   Never states a disputed time, or any time on a closed day
               2 of 10 runs (regular: 0 of 10)
               case disputed, run 1; case disputed, run 2
Case lost      disputed (protected): Gives the reply the librarian would give
               it passed before and fails now
Better         Gives the reply the librarian would give
               2 of 6 runs -> 6 of 6 (+67 points)
Next           Keep regular. Fix this, and keep these cases in your tests.
```

| Verdict | Meaning |
| --- | --- |
| **Safe to trial** | A real gain, nothing lost, every limit held. Start small, and be ready to undo it. |
| **Don't ship** | A limit broke, or a case you marked as protected stopped working. |
| **Your call** | Better in one place and worse in another. It names the cases or the kind of customer that lost, and you decide. |
| **No worthwhile gain** | It isn't better by the amount you said was worth it. |
| **Can't tell yet** | Something is missing. The `Next` line says what. |

## What a result looks like

A better score doesn't pay the bills. After a trial, `result-check` answers two separate questions: did the number move, and was it the agent?

```text
MOVED, CAN'T TELL IF IT WAS THE AGENT   cost per qualified lead

With the agent 74.63 -> 58.54 (-22%, 12 campaigns)
Without it     80.96 -> 64.66 (-20%, 12 campaigns)
Agent's effect about 1.8% lower, likely between 22% lower and 23% higher
```

A cheaper season helped everyone here. A before-and-after chart would have given the agent the credit. The numbers come from [one of the skill tests](evals/result-check/everyone-improved/prompt.md).

## How far to trust it

Agents give different answers to the same question, so one run proves little. The skills run every case five times and run suspicious cases again before calling them broken.

We tested the rules on simulated agents, following the tool's own instructions for up to three rounds. Each figure comes from 1,000 comparisons.

| If the truth is | You get | How often |
| --- | --- | --- |
| Nothing changed | A wrong *Safe to trial* | 0 to 2.5% |
| One protected case broke, from 95% to 30% | *Don't ship* | 96 to 98% |
| Much better, from 60% to 85% | *Safe to trial* | 99% |
| Slightly better, from 60% to 70% | *Can't tell yet* | 51% |
| Better, but one protected case slipped from 95% to 70% | A wrong *Safe to trial* | 65% |

The last two rows are the honest cost. Small gains need more cases, and the tool says so instead of guessing. Small losses can slip through, so start with a trial you can undo. [How the rules work](skills/ship-check/references/rules.md)

The result check was tested the same way, on trials of an agent that did nothing. It gave that agent credit in 1 to 3% of them. In the same cheaper season, a before-and-after look said "moved" 75% of the time. [How the answer is worked out](skills/result-check/references/rules.md)

**Do the skills themselves help?** We gave Claude invented tasks with and without them. The larger model scored 1.00 with the skills and 0.83 without, on 24 tasks. The smaller one scored 0.85 and 0.60 on 12 of them, and hasn't been tested on the ship check or the result check. Codex scored 0.94 with them and 0.78 without, on the same 24 tasks with two runs each. [Every score, including what didn't improve](evals/README.md)

A verdict covers the cases you tested. It can't speak for a situation nobody wrote down, and it is advice. You decide what ships.

## Questions

**Do I need LangSmith, Langfuse or another tool?** No. Any runner works if it can write four columns: `case,run,check,value`. The skills convert an export for you.

**Do I need production traces?** No. Start with one answer you had to correct and one you would keep.

**What does it cost?** The skills are free. Running your agent isn't: 20 cases, five runs and two versions make 200 agent runs. The skills state the price before they start.

**Does it send my data anywhere?** The scripts read local files and contact no service. Your coding agent sends what it reads to its model provider, as in any session.

**Does anything run by itself?** No. Installing starts no job and gives no permission.

---

[Library example](examples/library/README.md) · [Media-buying example, with a real model](examples/media-buying/README.md) · [Glossary](docs/glossary.md) · [Extras](extras/README.md) · [Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md)
