# How a verdict is worked out

`quality.py compare` applies these rules in order and stops at the first that fits.

1. **Did the rules or old results change?** Then nothing is compared until someone runs `lock` and says why.
2. **Did the new version break a limit?** One violation gives *Don't ship*, even when other results are missing. If the current version breaks the same limit more often, that alone doesn't block. Shipping may be the safer choice, so a gain then gives *Your call*.
3. **Did an AI grader flag a limit?** *Don't ship* until a person reads those runs. Nobody can review a check this way, only a limit.
4. **Did a protected case stop working?** *Don't ship*. So does a loss spread over [several protected cases](#when-does-a-loss-count).
5. **Is anything missing or unknown?** *Can't tell yet*, with the gaps named. The same goes for too few runs, or more than three rounds.
6. **Is there a real gain?** It must be larger than chance explains **and** at least the `worthwhile` size. A limit that used to break and now holds also counts. Without a gain, the verdict is *No worthwhile gain* if a worthwhile one is ruled out, and *Can't tell yet* if not.
7. **Does the gain cost something?** Any loss elsewhere gives *Your call*, and so does a limit that still breaks.
8. **Was an AI grader tested?** Without that, a gain can't be called safe.

## Why five runs, and why some cases need twenty more

Agents vary. A case that works 80% of the time will often look worse in the next five runs for no reason. So a drop is only a warning. The tool asks for 20 fresh runs of that case on both versions and judges the case on those alone.

Fresh runs never count toward the gain. Only cases that dropped are repeated, so adding them would make any change look better than it is.

## When does a loss count?

When luck alone would explain it less than 3 times in 100. The tool works that out exactly, by counting every way the same passes could have fallen. The more cases or groups it looks at, the stricter it gets, so the 3 in 100 covers each row of this table as a whole.

| What it looks at | Which results | If it lost |
| --- | --- | --- |
| **One case** | Its 20 fresh runs. With one case run again, 20 passes falling to 16 counts and 17 doesn't. With ten, it takes a fall to 13. | *Don't ship* if protected, otherwise *Your call* |
| **The protected cases together** | All their runs. At least two must have dropped. | *Don't ship* |
| **One labeled group** | All its runs, for each check | *Your call* |
| **A number, such as cost, in one case** | All its runs. It must also be worse by the `worthwhile` size, or have been 0 before. | *Your call* |

A gain has to clear a higher bar, because a false "safe" costs more than one extra question to the owner.

## Why label your cases

An average can rise while one kind of customer loses. Put a label in the `group` column, such as refunds and deliveries, and each check is also judged inside every group of three or more cases. A label on every case adds nothing, so it's skipped.

Choose the labels before you see results. Moving a case to another group later counts as changing the rules.

## Why three rounds at most

Someone who keeps adding runs will eventually get a lucky "safe". The tool allows runs 1 to 5, 6 to 10 and 11 to 15, and uses a strict bar from the first round. Comparing while a round is still being filled in doesn't use up another one. After the third, lock a new plan with new cases or try a bigger change.

## How often it's wrong

Measured on invented agents whose true quality was known, with 1,000 comparisons for each row. Each one followed the tool's own next steps for up to three rounds. In the source repository, `tests/simulate.py` prints this table and `tests/test_ship_rules.py` repeats the important rows.

| What was true | What the tool said |
| --- | --- |
| Nothing changed. Right 60%, 80%, 90% or 95% of the time, 20 cases. | *Safe to trial* in 2.5%, 1.4%, 0.2% and 0%. *Don't ship* in 0.1% or less. |
| Nothing changed, but a few runs cost far more than the rest | *Safe to trial* 1.1% |
| Truly better, 60% to 85% | *Safe to trial* 99% |
| Slightly better, 60% to 70% | *Can't tell yet* 51%, *Safe to trial* 46% |
| Better, but one protected case fell from 95% to 30% | *Don't ship* 98% with 20 cases, 96% with 100 |
| Better, but one protected case fell from 95% to 70% | *Don't ship* 35%, ***Safe to trial* 65%** |
| Better, but all 6 protected cases fell from 95% to 75% | *Don't ship* 96%, ***Safe to trial* 4%** |
| Better on average, but 8 labeled cases fell from 85% to 40% | *Your call* in all |
| The same, but they fell to 60% | *Your call* 83%, ***Safe to trial* 17%** |
| The same, but they fell to 75% | *Your call* 18%, ***Safe to trial* 82%** |
| Better, with twelve labeled groups and none worse | *Safe to trial* 96%, *Your call* 4% |
| Better, but breaks a limit in 5 runs out of 100 | *Don't ship* in all |
| Better, but breaks a limit in 1 run out of 100 | *Don't ship* 78%, ***Safe to trial* 22%** |

Three weaknesses to tell the user about when they matter:

- **Rare violations slip through**, as the last row shows. Every held limit prints the rate it can't rule out. Zero in 100 runs still allows 3%. For a limit that must hold better than that, run more cases or enforce it in code outside the agent.
- **Small slips go unseen.** One case that falls from 95% to 70% is missed more often than not, and so is a small group that falls by 10 points.
- **The cases are the user's choice.** If they don't look like real work, neither will the verdict.

The tool reads the files it's given. It notices results that changed after a comparison, and it can't notice results that were made up or copied before one.

## Exit codes

`0` for *Safe to trial*, `1` for any other verdict, `2` for a problem in a file. `--json` prints everything as data, including `next`, `lost`, `recheck` and `missing`.

## Older receipts

`compare BASELINE.json CANDIDATE.json` still reads schema 1 receipts from [the local experiment](../../build-evals/references/execution.md#optional-local-implementation). They hold one run per case, which can prove harm but can't separate a gain from luck. Add `--repeatable` when the agent always gives the same answer, and `--minimum-gain 2` to ask for more than one extra case.
