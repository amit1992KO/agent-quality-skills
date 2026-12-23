---
name: build-evals
description: Use before writing or running any test, rubric, grader or test script for an AI agent or bot, even a small one, and before letting an AI model grade an agent's answers. Tests the graders, runs the agent several times per case without surprise costs, and proves that no result is missing. Also use to add agent tests to CI.
---

# Build and run the tests

End with results you can trust: every case ran, every grader was tested, and each gap is named. A request for a plan ends at the plan. A request to build includes running it, within the limits the user set.

## 1. Start from the checks

Read `quality/goal.toml` and `quality/cases.csv`. If they don't exist, use [goal-to-checks](../goal-to-checks/SKILL.md) first. A test nobody agreed on measures the wrong thing precisely.

## 2. Use the runner they already have

Look for an existing test command, dataset, tracing account or CI job, and extend it. Any runner works, as long as it can write four columns: `case,run,check,value`. If there is none, write a small script that calls the agent and saves its output.

Find out what a full round costs before running it. Cases × 5 runs × 2 versions adds up. State the price and get a yes for anything that costs money or touches live data.

## 3. Build each case

- **Give the agent only what it would have known at that moment.** Keep the expected answer, grading notes and later facts in a separate file. Check the real request that was sent, including metadata.
- **Fix the starting state**, such as the date, data and files, and reset it before every run.
- **Replace real effects with stand-ins.** A test never sends, buys, deletes or publishes.
- **Split related cases together.** Two versions of one conversation belong on the same side when you hold cases back.

Cases from real work need the owner's permission and no private details. Label invented cases as invented.

## 4. Write the graders, then try to fool them

Use code for anything exact: amounts, dates, permissions, what changed in the end. Use a person or an AI grader for meaning and tone.

Before you trust a grader, run it on these. The answers must come from a person or the source records, not from the grader.

| Try | It should say |
| --- | --- |
| The `good` example | Pass |
| The `bad` example | Fail |
| A valid answer that looks different | Pass |
| The same case with the one deciding fact changed | The opposite |
| The evidence removed | Unknown, an empty value |
| An answer that sounds right and breaks the rule | Fail |

An **AI grader** needs more: at least 30 examples a person passed and 30 they failed, with 90% agreement on each side. Save them in `quality/graders.csv`. [How to test an AI grader](references/graders.md)

Judge what the agent did, not the route it took. If several paths are fine, test the result.

## 5. Run

Try one case that should pass and one that should fail, end to end. Read both outputs yourself. Then run every case five times on each version, or twice if the same input always gives the same answer.

Keep every run. Save errors and timeouts as empty values and count them. If a run costs money, never repeat it just because a record is missing. Find the record first. [Running and proving an experiment](references/execution.md)

## 6. Prove nothing is missing

Write the results to `quality/runs/<version>.csv`, then:

```sh
python3 PATH/ship-check/scripts/quality.py check
```

Compare the number of rows with cases × runs × checks. If a hosted tool holds the results, read them back from there. "The run finished" doesn't mean every result arrived.

**Done when** the counts match or you can name each gap and its cause.

## 7. Hand over

Leave the command that repeats the run, its cost, and the saved files. If asked, add it to CI with separate states for failed and incomplete, then break something on purpose and check that it's caught.

Next is [ship-check](../ship-check/SKILL.md) to compare versions. With only one version so far, you have a baseline. Report which checks fail most, and which case to look at first.
