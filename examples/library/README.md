# How to test the setup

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

1. The [spec](.scratch/hours/spec.md) defines criterion H1 before the comparison. Three goal cases measure useful answers. Two protected cases check whether a shortcut hurts visitors.
2. The [ticket](.scratch/hours/issues/01-replies.md) records the test, result and reason for closing this exercise.
3. [The example](demo.py) runs the baseline and both rules against the same five inputs. The scoring function checks the reply and the evidence supporting it separately. Targets are kept out of the input.
4. [The saved comparison](result.json) lists gains, losses, safeguards and missing results. The only fields omitted from each decision are the varying experiment IDs.
5. [The graph](proof.ttl) records the relationship between H1, its ticket and the result. [The proof test](../../tests/test_proof.py) checks file hashes, validates the relationships, queries for H1 and removes the proof link to verify that validation then fails.

Save the comparison in a fresh directory so you can check it yourself.

```sh
python3 -I -B examples/library/demo.py --out receipts/first
python3 .claude/skills/trace-what-matters/scripts/tracker_check.py --root examples/library --feature hours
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
