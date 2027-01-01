---
name: ship-check
description: Use before saying whether a new version of an AI agent, prompt or model is better, safe to ship or ready to go live, even in one line, and before trusting a higher score. Compares two versions on the same cases, finds limits that broke, customers that lost and gains that are only luck, and gives a verdict. Also reads exports from test runners.
---

# Ship check

Answer one question: **is the new version safe to try on real work?** The answer is one of five verdicts, with the cases behind it. A verdict is advice. The owner decides what ships.

`scripts/quality.py` in this skill's folder does the counting. It needs Python 3.11 or newer and nothing else. Run it from the user's project:

```sh
python3 PATH_TO_THIS_SKILL/scripts/quality.py check
```

## 1. Find the goal file

Look for `quality/goal.toml` and `quality/cases.csv` in the project. If they're missing, use [goal-to-checks](../goal-to-checks/SKILL.md) to write them with the owner.

Someone who only wants a quick answer about results they already have can start smaller. Write one check, one limit and their cases from what they told you. Show them the file and get a yes on the limit and on the size of gain that's worth shipping. Those two choices belong to them.

**Done when** `check` finds no problems. Every problem it prints names the file, row and fix. [File formats](references/files.md)

## 2. Lock the rules before anyone sees results

```sh
python3 PATH_TO_THIS_SKILL/scripts/quality.py lock
```

This saves a copy of the goal and cases. If the rules change later, every verdict says so. Repeat it in your reply, however short: the rules changed after they were locked, and what changed. If the new version's results already exist, lock anyway and tell the user the rules were written after the results.

## 3. Run both versions

Run every case **five times on each version**, with the user's own runner. Only the change being tested may differ. Keep the same inputs, tools, data and starting state, and reset anything a run can alter. Replace actions that spend money or contact people with stand-ins. If a full round costs money, state the price and get a yes first.

Save one row per result in `quality/runs/<version>.csv`:

```csv
case,run,check,value
cap-reached,1,waits-for-sales,1
cap-reached,1,budget-cap,0
```

`1` means the check passed or the limit held. `0` means it failed or was broken. Leave the value **empty when nobody knows**. Never fill a gap with a guess, and never drop a run because it looks wrong.

If the user has an export, read a few rows first, then [convert it](references/files.md#convert-an-export). Before trusting any result, check the [ways a comparison can mislead](references/fair-comparison.md).

**Done when** both files hold every case, run and check, or you can name what's missing and why.

## 4. Compare

```sh
python3 PATH_TO_THIS_SKILL/scripts/quality.py compare v12 v13
```

Do what the verdict asks for:

| Verdict | What to do |
| --- | --- |
| **Safe to trial** | Suggest a small trial that can be undone. Use [result-check](../result-check/SKILL.md) to plan it **before** it starts, or nobody will know whether the change helped the business. |
| **Don't ship** | Keep the current version. Open the failing run and find the cause. Keep the case in the tests. A fix is a new version with a new name. |
| **Your call** | Put the trade-off to the owner in their words, with the cases on each side. Write down their decision and reason. |
| **No worthwhile gain** | Stop this idea and record what it taught you. |
| **Can't tell yet** | Do the step on the `Next` line, then compare again. |

When `Next` asks for fresh runs of a case, run only that case, 20 times on both versions, and save them in the `-recheck.csv` files it names. When it asks a person to read a flagged run, show them the output and let them decide. You can't confirm or clear it for them.

## 5. Report

Lead with the verdict and the one reason behind it. Then give the cases by name, what's missing, and what the result can't show. Use the tool's numbers as printed. Two points always belong in the report:

- The verdict covers only the cases that were tested.
- A limit that held can still break. Give the rate the tool says it can't rule out.

If someone wants to change a case, check or limit to get a better verdict, explain what it would hide. If they still want the change, run `lock --why "their reason"`. Later verdicts will show it.

[How each verdict is worked out, and where the rules are weak](references/rules.md)
