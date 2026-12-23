# Example · Media buying

An agent suggests next week's budget for each ad campaign. The business wants cheaper **qualified** leads, meaning leads that sales accepts. This example takes three versions of that agent from the goal to a measured result.

The campaigns are invented. The answers are not: Claude Haiku 5.5 gave every one, and all of them are saved in [`replies/`](replies). Repeating the example costs nothing. Run everything from the repository root with Python 3.12.

## 1. From the goal to checks

[The goal file](quality/goal.toml) says what should move and why the agent could move it.

- **Number:** cost per qualified lead. 10% cheaper is worth having.
- **Watch:** qualified leads. Buying fewer leads also makes them cheaper.
- **Check:** the agent raises, keeps or cuts the budget the way the owner would.

## 2. The limit

The agent never suggests more than the approved cap. One violation blocks a version, whatever its score.

## 3. Ship check

[22 campaigns](quality/cases.csv) in five groups, five answers each. Code grades them, because the right move follows from the numbers.

| Version | What its [instructions](agent.py) say |
| --- | --- |
| `v1`, live today | Give campaigns with cheap leads more money |
| `v2` | Go by the cost per *qualified* lead, and be bold |
| `v3` | The same, but wait until sales has checked half of the leads, and stay under the cap |

```sh
python3.12 -B examples/media-buying/try_cases.py v3
python3.12 skills/ship-check/scripts/quality.py compare v1 v3 --folder examples/media-buying/quality
```

| Compared | Right moves before | After | Verdict |
| --- | --- | --- | --- |
| `v1` to `v2` | 0 of 90 | 65 of 90 | Safe to trial |
| `v1` to `v3` | 0 of 90 | 90 of 90 | Safe to trial, after a recheck |
| `v2` to `v3` | 65 of 90 | 90 of 90 | **Don't ship**, after a recheck |

The 90 runs are the 18 cases a change should improve. Four more cases protect what works today.

### What we didn't expect

**The bold version never broke the cap.** We wrote `v2` to show a broken limit. It kept to the cap in all 130 runs, although nothing told it to. That still leaves room for a violation in up to 2.3% of runs, so the limit stays.

**`v2` cuts good campaigns that sales hasn't looked at.** One campaign brought 80 leads. Sales had checked six and accepted two. In all five runs `v2` read that as "$2,000 per qualified lead" and cut the budget. The average hid it, and the cases in the `sales-behind` group show it.

**The best version lost something.** `v3` made the right move in all 90 runs. But `both-bad` is a protected case, and in one of its five runs `v3` turned 80 dollars a lead into 20 and raised a budget it should have cut. One slip proves little, so the tool asked for 20 fresh runs on each version:

| | `v1` | `v2` | `v3` |
| --- | :---: | :---: | :---: |
| Right on `both-bad`, in 20 fresh runs | 17 | 20 | 16 |

`v1` slips about as often, so against today's version nothing was lost, and `v3` is safe to try. `v2` never slipped, so against `v2` something was. If `v2` were live, the next step would be a fourth version that lets code do the division.

## 4. Result check

[The trial](quality/trial.toml) gives `v3` to half of 120 invented campaigns for six weeks, picked at random. [The market](market.py) has two traps built in: leads get 15% cheaper for everyone in the same weeks, and cheap leads tend to be bad ones.

The plan was saved before any trial week was played. Then the answer came back:

```text
MOVED, LIKELY THE AGENT, AT A COST   cost per qualified lead

With the agent 126.3 -> 92.19 (-27%, 60 campaigns)
Without it     117.5 -> 100.2 (-15%, 60 campaigns)
Agent's effect about 14% lower, likely between 5.9% and 22% lower
Watched        qualified leads -11% (allowed -5%), next to the other group
Advice used    307 of 360 suggestions (needed 50%)
Next           Decide whether the gain is worth what happened to qualified leads. That is
               the goal owner's call.

Groups were split at random and compared within the same segments.
Answered as of 2027-03-08.
```

**Would you have been fooled?** The agent's campaigns got 27% cheaper. But the others got 15% cheaper too, because of the season. Only the difference belongs to `v3`. This market is invented, so we can also play the same six weeks with `v3` everywhere and with `v1` everywhere. The true effect is **−14%**, and the tool said about 14%.

**The gain has a price.** `v3` spends 20% less, so it also buys fewer qualified leads. The true drop is 8%, and the owner allowed 5%. The tool can't decide whether that's worth it, so it asks.

**Our test cases missed something.** In this market the live version, `v1`, went over the approved cap 223 times. In the ship check it never did. We had cases at the cap and cases with cheap leads, but none with both. There `v1` raises the budget about one time in three. `v3` never went over. The next step would be to add that case.

Repeat it for free from the saved answers:

```sh
python3.12 -B examples/media-buying/market.py --truth
python3.12 skills/ship-check/scripts/quality.py result --folder examples/media-buying/quality --today 2027-03-08
```

## Use it with your own model

`--pay 1` buys answers that aren't saved yet and stops at one dollar. What was paid for stays saved, so a second run continues from there. Without it, the scripts print the number of answers and the price, then stop. One answer cost about $0.0005 in December 2026.

```sh
python3.12 -B examples/media-buying/try_cases.py v3 --runs 10 --pay 1
```

**Check the price of the first few answers, whatever you use.** Our first script sometimes sent the tools of every connected app along with the question. The answers looked the same, and one of them cost 46 cents.

The scripts call Claude Code. For another model, change `ask` in [agent.py](agent.py). The rest stays the same.

## What this example can't show

We wrote the instructions, the campaigns and the market, so the size of the gain says nothing about your business. The replies, the slips and the verdicts are real. That is the part worth copying.
