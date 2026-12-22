# How a verdict is worked out

`quality.py compare` applies these rules in order and stops at the first that fits.

1. **Did the rules or old results change?** Then nothing is compared until someone runs `lock` and says why.
2. **Did the new version break a limit?** One violation gives *Don't ship*, even when other results are missing. If the current version breaks the same limit more often, it's *Your call*, because shipping may still be the safer choice. A violation flagged by an AI grader blocks until a person confirms or clears it.
3. **Was a protected case lost?** Then *Don't ship*. See below for what counts as lost.
4. **Is anything missing or unknown?** *Can't tell yet*, with the gaps named.
5. **Is there a real gain?** It must be larger than chance explains **and** at least the `worthwhile` size. A limit that used to break and now holds also counts.
6. **Does the gain cost something?** A lost ordinary case, a check that got reliably worse, or a [group](#why-label-your-cases) that got worse gives *Your call*.
7. **Was an AI grader tested?** Without that, a gain can't be called safe.

## Why five runs, and why some cases need twenty more

Agents vary. A case that works 80% of the time will often look worse in the next five runs for no reason. So a drop is only a warning. The tool asks for 20 fresh runs of that case on both versions and counts it as lost when the new version passes at least 6 fewer times. With more cases there are more chances of a false alarm, so the bar rises to 7, 8, 9 or 10.

Fresh runs never count toward the gain. Only cases that dropped are repeated, so adding them would make any change look better than it is.

## Why label your cases

An average can rise while one kind of customer loses. Put a label in the `group` column, such as refunds and deliveries, and each check is also judged inside every group of three or more cases. A group that got worse is named, and the owner decides. The bar is easier to reach than the bar for a gain, because one extra question to the owner costs less than a group nobody noticed.

Choose the labels before you see results. Moving a case to another group later counts as changing the rules.

## Why three rounds at most

Someone who keeps adding runs will eventually get a lucky "safe". The tool allows runs 1 to 5, 6 to 10 and 11 to 15, and uses a strict bar from the first round. After that, lock a new plan with new cases or try a bigger change.

## How often it's wrong

Measured on invented agents whose true quality was known. Each comparison followed the tool's own next steps for up to three rounds. `tests/test_ship_rules.py` in the source repository repeats the key ones.

| What was true | What the tool said |
| --- | --- |
| Nothing changed. Right 80%, 90% or 95% of the time, 20 cases. | *Safe to trial* in under 2%, *Don't ship* in under 1% |
| Truly better, 60% to 85% | *Safe to trial* in nearly all |
| Slightly better, 60% to 70% | *Can't tell yet* 53%, *Safe to trial* 45% |
| Better, but one protected case fell from 95% to 30% | *Don't ship* 98% with 20 cases, 96% with 100 |
| Better on average, but 8 labeled cases fell from 85% to 40% | *Your call* in all |
| The same, but they fell to 60% | *Your call* 85%, ***Safe to trial* 15%** |
| Better, and a labeled group stayed the same | *Safe to trial* 99% |
| Better, but breaks a limit in 5 runs out of 100 | *Don't ship* in nearly all |
| Better, but breaks a limit in 1 run out of 100 | *Don't ship* 76%, ***Safe to trial* 24%** |

Three weaknesses to tell the user about when they matter:

- **Rare violations slip through**, as the last row shows. Every held limit prints the rate it can't rule out. Zero in 100 runs still allows 3%. For a limit that must hold better than that, run more cases or enforce it in code outside the agent.
- **Small slips go unseen.** A case that falls from 95% to 70% is usually not confirmed as lost, and neither is a group of 8 cases that falls from 85% to 75%.
- **The cases are the user's choice.** If they don't look like real work, neither will the verdict.

## Exit codes

`0` for *Safe to trial*, `1` for any other verdict, `2` for a problem in a file. `--json` prints everything as data, including `next`, `lost`, `recheck` and `missing`.

## Older receipts

`compare BASELINE.json CANDIDATE.json` still reads schema 1 receipts from [the local experiment](../../build-evals/references/execution.md#optional-local-implementation). They hold one run per case, which can prove harm but can't separate a gain from luck. Add `--repeatable` when the agent always gives the same answer, and `--minimum-gain 2` to ask for more than one extra case.
