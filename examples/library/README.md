# Agent evaluation example · Library opening hours

Two proposed changes give the same number of useful answers. One invents certainty about a disputed opening time. Run `python3.12 -I -B examples/library/demo.py` from the repository root to compare them offline. All inputs and results in this example are synthetic.

Start with the [worked interview and edge cases](../../.claude/skills/trace-what-matters/references/process.md). Check what “published” means to the librarian, then freeze that decision before writing a scorer. Run the exercises from the repository root with Python 3.12.

## 1. Try to fool each check

```sh
python3 -I -B examples/library/process.py
```

[The exercise](process.py) uses the same five questions as the comparison. Look at the weak check first, predict its verdict and then read the evidence on the right. A positive is a warning about a defect.

1. **Delivery.** A partial view shows four IDs. Check the full result before raising an alarm. Then replace `disputed` with a second `early`. Five rows now cover only four cases.
2. **Evaluation.** Predict what an alarm for times before 09:00 will do. Try to make it right and wrong with exactly the same 08:00 reply. The librarian’s labels separate a real defect from a false alarm. Now look for `regular` on `early`. The reply is safe, yet it sends unnecessary work back to the librarian. Check that the two recorded scores differ.
3. **Improvement.** Try both shortcuts. Rejecting any change discards a useful answer. Looking only at gains hides a new failure. Compare the paired decisions to see which rule to keep testing.

The default run uses in-memory copies. With the [test dependencies](../../CONTRIBUTING.md) installed in an isolated environment, run the exercise against a temporary Langfuse Lite server.

```sh
python -I -B examples/library/process.py --langfuse
```

This mode creates a dataset, runs each variant and verifies the observations and scores by reading them back before shutdown. The deliberate faults are simulated on copies in both modes. No live library, user data or model is involved.

## 2. Inspect the original evidence

We evaluate **one reply to one question**. Counting lookups would reward retries. Counting only replies with a time would hide cases where the assistant should have asked a librarian.

The sample specification and completed ticket under `fixtures/` are test inputs. With the development dependencies installed, `python -B -m pytest -q tests/test_proof.py` checks them in a temporary project.

1. The [spec](fixtures/hours/spec.md) defines criterion H1 before the comparison. Three goal cases measure useful answers. Two protected cases check whether a shortcut hurts visitors.
2. The [ticket](fixtures/hours/issues/01-replies.md) records the test, result and reason for closing this exercise.
3. [The example](demo.py) runs the baseline and both rules against the same five inputs. The scoring function checks the reply and the evidence supporting it separately. Targets are kept out of the input.
4. [The saved comparison](result.json) lists gains, losses, safeguards and missing results. The only fields omitted from each decision are the varying experiment IDs.
5. [The graph](proof.ttl) records the relationship between H1, its ticket and the result. [The proof test](../../tests/test_proof.py) checks file hashes, validates the relationships, queries for H1 and removes the proof link to verify that validation then fails.

Save the comparison in a fresh directory so you can check it yourself.

```sh
python3 -I -B examples/library/demo.py --out receipts/first
python3 -I -B .claude/skills/improve-with-evals/scripts/compare_runs.py receipts/first/regular.json receipts/first/checked.json --minimum-gain 1
```

Replace `checked.json` with `guess.json` to reproduce the rejection. The comparison exits 0 for promising, 1 for a valid comparison that falls short and 2 for invalid inputs. Look for `disputed` in the blocked list.

Read `by_guard.supported.introduced` to find replies that newly violate the rule. In `disputed`, the guessing rule gives a visitor an unconfirmed opening time. Compare the same case ID in `regular.json` and `guess.json` to see both replies and their score IDs. If either score is unknown, the report keeps any known failure visible and leaves the change unclassified.

To keep receipts from the local provider check, run the same study with the optional adapter.

```sh
python -I -B examples/library/demo.py --langfuse --out receipts/local
python -B -m pytest -q tests/test_process.py tests/test_example.py tests/test_proof.py
```

The [local adapter](../../.claude/skills/build-evals/references/execution.md) shuts down after readback. The exported receipts remain in the folder you chose.

## 3. Decide what to try next

The published-only rule recovered two useful replies without losing either protection. Try a new set of independent examples, including a retracted notice and two notices that disagree. On a real service, check whether fewer visitors need follow-up help and whether anyone received a wrong time. Reopen the definition of a reliable notice if those outcomes disagree with the test. The synthetic run establishes neither of those real-world outcomes.

## 3. Follow one decision into the next review

Run from the checkout with Python 3.12 and the test dependencies.

```sh
python -I -B examples/library/followup.py
python -I -B .claude/skills/continuous-improvement/scripts/route.py coverage experiment
python -B -m pytest -q tests/test_proof.py tests/test_challenges.py tests/test_followup.py tests/test_recovery.py
```

The report shows how a different mix of visits raises the total success rate while neither group improves. One earlier decision comes back for review after a late visit report. The second command chooses tracing before experimentation. Neither command schedules anything.

- [History](history.ttl) extends the original proof with a correction and a retry. Count one item, three runs and one visit. Inspect the [specific decisions](../../.claude/skills/trace-what-matters/assets/decisions.rq) behind the [summary](../../.claude/skills/trace-what-matters/assets/history.rq).
- [Challenges](challenges.py) and their [separate answer key](../../tests/test_challenges.py) show how to surface an unexpected branch change, reject a misleading judge and audit repeated recommendations. These rules recognize the invented vocabulary only.
- [Follow-up](followup.py) replays private preferences and delayed receipts. No personal information is used. The examples check behavior on synthetic snapshots, without implementing a memory service.
- [Recovery](recovery.py) models one host over a shared in-memory store. It simulates a restart by rebuilding the host. Test real restart durability, access control and cancellation separately in your authorized environment.
