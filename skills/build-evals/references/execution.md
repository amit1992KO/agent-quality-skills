# Run an experiment and prove what happened

## Before the first paid or shared run

Write down the version, model and settings, the cases, runs per case, the most you'll spend and what would make you stop. For a hosted tool, confirm the account, project, region, who can see the data and how to delete it. Keep data local if nobody approved sending it out.

After the first few runs, compare what they really cost with your estimate, one by one. Stop if any of them is far above it, and have the runner stop by itself at the spending limit. The answers won't show the problem: a runner that sends extra tools or context along can cost 1,000 times more and reply the same. With `claude -p`, add `--strict-mcp-config` to leave connected apps out, and read `total_cost_usd` from `--output-format json`.

Search the actual request for leaks. The expected answer often slips in through metadata.

## During the run

- Give every attempt its own ID, and keep the case name the same across runs and versions.
- Mix the order of the two versions, so a slow hour or a data change affects both.
- When a run crashes, save it as unknown and carry on. If many crash, stop and find out why.
- Track what was spent, skipped and lost, separately from what passed.

## After the run

1. Read the results back from where they're stored, past the last page.
2. Compare expected and found IDs in both directions. Five rows can still be four cases and a duplicate.
3. Check that each score belongs to the right output. Open three and look.
4. Test the check itself: hide one result and confirm you notice.

A failed check that arrived intact is a good record of a bad answer. Keep the two questions apart: did the record arrive, and was the answer good?

## In CI

Report passed, failed and incomplete as three different states. Block on a broken limit. Never let a partial run replace the last complete baseline.

## Optional local implementation

[local_experiment.py](../scripts/local_experiment.py) runs a small invented experiment against a temporary [Langfuse Lite](https://langfuse.com/docs/langfuse-lite) server on your own machine. It creates a dataset, runs each version, and reads every result back before shutting down. Use it to learn the workflow or when a project has no isolated place to test.

It needs Python 3.12, `langfuse==5.3.0` and `langfuse-lite==0.1.2` in a disposable environment. From this skill's folder:

```sh
python -I -B scripts/local_experiment.py
```

The smoke test returns two cases, one right and one wrong on purpose. For your own cases, import the module in a fresh process, build a `Study`, and call `run_local(study, {"current": old_task, "new": new_task})`.

| Setting | What it takes |
| --- | --- |
| Case | Exactly `id`, `group` (`goal` or `protect`), `slice`, `input` and `target`. The agent sees only `input`. |
| Grade function | Gets input, output and target. Returns `quality` and each named limit as `1` or `0`. |
| Size | Up to 50 cases, one run each |
| Result | One receipt per version. By default it stores hashes of the outputs. `retain_synthetic_outputs=True` keeps the invented text. |

Put grading notes inside `target`. Extra top-level fields are refused. Use invented data only, because the server records the expected answers too. It runs your functions as they are, so give it only code you trust. A passing local run says nothing about a hosted or live system.

[ship-check](../../ship-check/references/rules.md#older-receipts) can compare two receipts directly.
