---
name: result-check
description: Use before saying, even in one line, that an AI agent or bot saved money, cut tickets, raised sales or moved any business number, before trying a new version on part of the real work, and before reading the results of a trial. Plans a fair trial, separates the agent's effect from season and luck, and says when nobody can know.
---

# Result check

Answer two questions, and keep them apart:

1. **Did the number move?** Moved, got worse, didn't move enough, or can't tell yet.
2. **Was it the agent?** Likely, possible, unlikely, unknown, or can't tell yet.

Prices, seasons and easier work also move numbers. Only a fair comparison group can rule them out, and it has to be chosen **before** the trial starts. So most of this work happens before there is anything to measure.

`scripts/quality.py` in the [ship-check](../ship-check/SKILL.md) folder does the counting. It needs Python 3.11 or newer and nothing else.

**Someone already has results and no plan?** Skip to [step 4](#4-when-the-trial-already-happened).

## 1. Agree on the trial

You need a `[measure]` in `quality/goal.toml`, with at least one `[[watch]]`. If they're missing, use [goal-to-checks](../goal-to-checks/SKILL.md). A new version should pass a ship check first.

Ask the owner, one question at a time:

- *What gets the agent's new version, and what doesn't?* This is the **unit**: a campaign, a customer, a store. Pick one where using the agent on some doesn't affect the others.
- *Can half of them, picked at random, get it?* Random is the only split that supports "likely the agent". If the owner has to choose the groups, use `matched`. With no second group, use `none`, and say now that the cause will stay unknown.
- *When does it start and end?* Cover at least one full cycle of the business, such as whole weeks.
- *Do people decide whether to follow the agent?* If so, agree how much of its advice must be used for the trial to count, as `advice_used`.

Write the answers in `quality/trial.toml`:

```toml
version = "v13"
start = 2027-01-11
end = 2027-02-07
split = "random"        # or "matched" or "none"
units = "campaigns"
advice_used = 0.5       # leave out when the agent acts by itself
```

Then export past results to `quality/business.csv`, one row for each unit and date: `date,unit,segment,spend,qualified_leads`. Include twice the length of the trial if you can. [File formats and exports](references/files.md)

## 2. Plan it

```sh
python3 PATH_TO_SHIP_CHECK/scripts/quality.py plan-trial
```

This picks the groups, saves the rules, and estimates **the smallest change the trial would notice**. Give the owner that number in their own terms: "This trial would notice a drop of about 13%. You said 10% is worth having, so it could miss it." If the agent will treat units very differently, such as raising some budgets and cutting others, add that the trial needs about three times as many units.

If a warning says the trial is too weak, settle it now. The honest choices are more units, a longer trial, or not running it. A larger `worthwhile` only hides the problem.

**Done when** the owner has seen the smallest change, the groups and any warning, and still wants the trial. Starting it is their action. You never switch an agent on, move money or contact anyone.

## 3. Read the result

While the trial runs, the tool shows no numbers, because stopping at a lucky moment is the easiest way to be wrong. When it ends, add the new rows to `business.csv` and run:

```sh
python3 PATH_TO_SHIP_CHECK/scripts/quality.py result
```

A first answer may leave out recent results that haven't settled. Wait for the date it prints and run it once more. That second answer is final.

Lead your report with the headline, then the agent's effect with its range, every watch measure, and what was left out. Use the numbers as printed. Then combine it with what the tests said:

| | The agent helped | It didn't |
| --- | --- | --- |
| **It behaved better in tests** | Keep it. Turn the improved cases into `protect` cases. | The `because` behind the check is probably wrong. Go back to [goal-to-checks](../goal-to-checks/SKILL.md). |
| **It didn't, or nobody tested** | Keep it, and find out what changed so a check can protect it. | Drop the change. If the number moved anyway, something else moved it. |

- **At a cost** means a watch measure went past its limit. Put both numbers to the owner. It's their trade-off. If the main number didn't clearly improve, suggest pausing the agent.
- **Not really tested** means people set the advice aside. Find out why before judging the agent.
- **Can't tell** is an answer. Say what a stronger trial would need.

## 4. When the trial already happened

Say first what can still be learned. Without a group that was chosen beforehand, the strongest possible answer is "the number moved, and we don't know why".

- **Some units never got the new version.** List both groups in `groups.csv` and use `split = "matched"`. The most it can say is "possible", because whoever chose the groups may have had a reason.
- **Everyone got it.** Use `split = "none"`, report the movement, and offer to plan a fair trial of the next version. Even a one-line answer adds that only a comparison with units that don't have the agent can show the cause.

Don't look for a time window, segment or measure that makes the result look better. If you're asked to, explain that after enough tries one will look good by luck.

[How the answer is worked out, and how often it's wrong](references/rules.md)
