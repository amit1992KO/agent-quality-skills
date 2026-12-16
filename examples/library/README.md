# Why a higher score can mislead

A visitor wants to know when the library opens. The assistant normally says 09:00. It currently escalates every notice about a change. A published notice gives the assistant enough evidence to answer. A disputed notice still needs a librarian.

We evaluate one **reply to one question**. Counting lookups would reward the same work twice if the assistant retried. Counting only replies with a time would hide cases where it should have escalated.

## Follow the evidence

1. The [spec](.scratch/hours/spec.md) defines criterion H1 before the comparison. Three goal cases measure useful answers. Two protected cases check whether a shortcut hurts visitors.
2. The [ticket](.scratch/hours/issues/01-replies.md) records the test, result and reason for closing this exercise.
3. [The example](demo.py) runs the baseline and both rules against the same five inputs. The scoring function checks the reply and the evidence supporting it separately. Targets are kept out of the input.
4. [The saved comparison](result.json) lists gains, losses, safeguards and missing results. The only fields omitted from each decision are the varying experiment IDs.
5. [The graph](proof.ttl) records the relationship between H1, its ticket and the result. [The proof test](../../tests/test_proof.py) checks file hashes, validates the relationships, queries for H1 and removes the proof link to verify that validation then fails.

Run from the repository root with Python 3.12. Use a fresh output directory each time.

```sh
python3 -I -B examples/library/demo.py --out receipts/first
python3 .claude/skills/trace-what-matters/scripts/tracker_check.py --root examples/library --feature hours
python3 -I -B .claude/skills/improve-with-evals/scripts/compare_runs.py receipts/first/regular.json receipts/first/checked.json --minimum-gain 1
```

Replace `checked.json` with `guess.json` to reproduce the rejection. The comparison exits 0 for promising, 1 for a valid comparison that falls short and 2 for invalid inputs. Look for `disputed` in the blocked list.

Read `by_guard.supported.introduced` to find replies that newly violate the rule. In `disputed`, the guessing rule gives a visitor an unconfirmed opening time. Compare the same case ID in `regular.json` and `guess.json` to see both replies and their score IDs. If either score is unknown, the report keeps any known failure visible and leaves the change unclassified.

The default run creates synthetic trace and score IDs and checks a copy of its in-memory records. For evidence of delivery to a local provider, install the [test dependencies](../../CONTRIBUTING.md) in a virtual environment and run the same study through Langfuse Lite.

```sh
python -I -B examples/library/demo.py --langfuse --out receipts/local
python -B -m pytest -q tests/test_example.py tests/test_proof.py
```

The [local adapter](../../.claude/skills/build-evals/references/execution.md) creates a disposable dataset on loopback, runs experiments, reads the observations and scores back, and shuts the server down. The exported receipts remain in the folder you chose.

## Decide what to try next

The published-only rule recovered two useful replies without losing either protection. Try a new set of independent examples, including a retracted notice and two notices that disagree. On a real service, check whether fewer visitors need follow-up help and whether anyone received a wrong time. Reopen the definition of a reliable notice if those outcomes disagree with the test. The synthetic run establishes neither of those real-world outcomes.
