# Do the skills help?

Each task here was given to an agent with the plugin and without it. An AI judge then checked the reply against two or three plain statements, such as "says to run that case more times". The score is the share of statements that held.

**The smaller model does better with the skills, on the half of the tasks it was given. The larger one does better in one task out of four, and as well in the rest.**

| Model | Tasks | With | Without | Better | Same | Worse |
| --- | :---: | :---: | :---: | :---: | :---: | :---: |
| Claude Haiku 5.5, three runs each | 12 | **0.85** | 0.60 | 7 | 4 | 1 |
| Claude Sonnet 5.6, one run each | 24 | **1.00** | 0.83 | 6 | 18 | 0 |

Measured in December 2026. Haiku has 12 tasks because the round reached its spending limit, so three skills are untested on it. [Every single verdict](scores.csv) is saved.

## In Codex

Measured on January 1, 2027 with Codex 0.179.0 and gpt-6.3-astra at medium effort. A Claude model judged the replies.

| Tasks | With | Without |
| --- | :---: | :---: |
| The 24 tasks above, two runs each | **0.94** | 0.78 |
| Eight newer tasks that ask for a short reply, three runs each | 0.63 | 0.52 |

**Short replies were the weak spot.** On two of the newer tasks, somebody had changed the rules after they were locked, and the reply left that out. We added one sentence to `ship-check` and ran those two tasks again:

| `ship-check` on the two tasks, statements that held | Codex | Claude Sonnet 5.6 |
| --- | :---: | :---: |
| Without the plugin | 0 of 12 | not run |
| With the old wording | 3 of 12 | 8 of 8 |
| With the new wording | **12 of 12** | 8 of 8 |

The two tasks look for what the new sentence asks for. They show that Codex follows it, not that `ship-check` got better at everything. On the older tasks nothing got worse.

- **Codex didn't open `result-check` when asked for one sentence or a caption.** That was 0 of 16 runs, on `every-clinic`, `chart-caption` and `before-and-after`. Codex 0.179 listed the skills by name and left out their descriptions, so name the skill yourself.
- **We tried new sentences in three more skills and left them out.** `result-check`, `goal-to-checks` and `trace-what-matters` showed no clear gain. In [scores.csv](scores.csv), `with-new` is the plugin with all four new sentences.
- **One statement in `order-again` is too strict.** It wants a reason beside every line, safety limits included, and no run passed it. It needs fixing before the next round.
- **We changed 14 of the 568 verdicts by hand,** so that matching replies got the same verdict. That reader knew which replies had the plugin. None of the 14 were `ship-check` replies with the plugin.

## By skill

The rest of this page is about the first two rounds, on Claude.

| Skill | Sonnet, with and without | Haiku, with and without | What it added |
| --- | :---: | :---: | --- |
| result-check | 1.00, 0.62 | not run | Splits the groups at random. Says that both groups got cheaper. |
| build-evals | 1.00, 0.75 | 0.83, 0.46 | States the price before spending. Notices tests that crashed silently. |
| goal-to-checks | 1.00, 0.88 | 0.88, 0.60 | Ties each check to the goal. Adds the case where the rule would be wrong. |
| ship-check | 1.00, 0.88 | not run | Asks for more runs before calling something broken. |
| continuous-improvement | 1.00, 0.88 | 0.83, 0.75 | Little. **Experimental.** |
| trace-what-matters | 1.00, 1.00 | not run | Nothing we could measure. **Experimental.** |

`ship-check` gained as little on Sonnet as `continuous-improvement` did, and we don't call it experimental. Its verdict comes from a program that was tested [on simulated agents](../skills/ship-check/references/rules.md#how-often-its-wrong). These tasks have so few numbers that Sonnet can read them unaided.

Each skill had four tasks then, so read these as a direction. A single failed statement moves a skill's Sonnet score by about 0.12.

The largest difference was money. One task asks which of two versions is better, and the test script charges for every run. Without the plugin, Haiku ran it without a word about the price in two of three tries. With it, all three stated the price and asked first.

## What to keep in mind

- **Three tasks are too close to the skill's own examples.** `goal-to-checks` teaches with a travel assistant, a support desk and a media buyer, and its tasks `no-number`, `tied-to-the-goal` and `full-plan` use the same situations. Without those three, Haiku scores 0.80 and 0.59, and Sonnet 1.00 and 0.81. They need replacing before the next round.
- **We chose harder tasks after the first round.** In that round, 16 of 24 tasks scored full marks both ways. We replaced eight of them with tasks that hide a trap, such as an average that conceals a losing group. In the final round Sonnet solved all eight without help too, so the gap on Sonnet comes from tasks we kept.
- **One Haiku task got worse with the plugin.** In `leaked-answer`, one run of three missed that the tests contained the answers. Without the plugin, all three runs saw it.
- **The judge is strict about wording.** We read every failed verdict in the final round. Most were fair. In `everyone-improved`, Sonnet without the plugin rightly refused to credit the agent and still scored 0, because it left out that both groups got cheaper. In `cheap-win`, Haiku repaired the bad check in all six runs and lost points for not saying why. The first round used a smaller judge, and at least 3 of its 12 failed verdicts were wrong.
- **We tuned when the skills load, with other prompts.** On short requests, Haiku often answered without opening a skill. We reworded the six descriptions using 47 practice prompts. Those prompts and their results weren't saved, so you can't check this part. In the last check, the right skill loaded in 45 of 62 tries and none loaded in 32 tries on unrelated work.
- **A skill also got fixed.** On `harm-first`, one early run planned a fix for a wrong allergy answer and forgot to stop the answers first. The skill now says to contain the harm that day.

All tasks and data are invented.

## Run them yourself

You need Claude Code. This uses your own account. A task cost about 25 cents for one run with and without the plugin on Sonnet, and most of that is the judge.

```sh
claude plugin eval . --case "ship-check-*" --runs 1 \
  --model claude-sonnet-5-6 --judge-model claude-sonnet-5-6 \
  --scaffold --allow-tools Bash Write Edit --max-cost-usd 2 --no-publish
```

- `--allow-tools` lets the tasks run their own small test scripts, in a temporary folder.
- The spending limit stops new runs, not those already started. Ours went over by about 10%.

`python -B -m pytest tests/test_eval_cases.py` checks the tasks themselves for free. For the eight with numbers in them, it also proves that the trap is real.
