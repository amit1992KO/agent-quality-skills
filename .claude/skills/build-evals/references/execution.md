# Run the experiment and prove what happened

First read the [stage workflow](../../trace-what-matters/references/stage-work.md). Resolve the evaluation spec, authority, tickets, blockers, ontology and plan. Freeze the cases, evidence and decision rule before a write or paid run.

## Reuse what is installed

Use the owning project’s runner, data model and required checks. A new provider is unnecessary when the current runner can reproduce inputs, score independently and preserve evidence. For hosted experiments verify credentials by scope without exposing their values. Confirm organization, project, region, readback, visibility, retention, quota, model spend and rollback first. Keep approved data local when export is out of scope.

| Need | Existing route |
|---|---|
| Find a decision or explain a missing signal | `trace-what-matters` and the project's audit, workflow and destination records |
| Choose labels and implement experiments | Provider skill and documented SDK. For Langfuse read `setting-up-evals` and `create-dataset`. Verify the [dataset contract](https://langfuse.com/academy/datasets), [choice of metric](https://langfuse.com/academy/evaluate/choosing-what-to-evaluate), [evaluator design](https://langfuse.com/academy/evaluate/writing-evaluators) and [experiment API](https://langfuse.com/docs/evaluation/experiments/experiments-via-sdk). For an existing LangSmith installation use [LangChain’s experiment skill](https://github.com/langchain-ai/langchain-skills) and the existing workspace. |
| Capture edits or review outcomes | Provider feedback skill. Keep observed actions separate from inferred satisfaction. Sample nonresponses independently. |
| Calibrate a judge | [Calibration](#calibrate-judgments) and the provider's judge-calibration workflow if installed. |
| Bug, changed behavior or release | `diagnosing-bugs`, `tdd`, existing CI and provider CI guidance. When available use gstack `eval-plan` for paid experiment design and spending limits. |

For Langfuse, review the goal, source distribution, input/target/metadata schema, initial sample and metric set with the operator before creating a live dataset or evaluator. A synthetic prototype never certifies user labels. Keep the evaluated model blind to targets and future data. Keep grader instructions independent of untrusted content.

## Mapping behavior to scores

Keep the original behavior code and rule revision on the evaluation side. Name each safeguard positively. For example, the action `used_superseded_preference` violates `current_preferences_respected`. Decide whether a behavior is a hard block or a diagnostic finding with the owner. Keep soft preferences outside the blocking guard list.

The local adapter round-trips exactly five case fields. Put a synthetic behavior definition inside the evaluator-only `target`. For example, when a buyer has chosen to see a watchlist, use this case.

```json
{
  "id": "A",
  "group": "goal",
  "slice": "unqualified",
  "input": {"qualified": false},
  "target": {
    "advice": "watch",
    "behavior": {"code": "recommended_before_qualification", "revision": "v1"}
  }
}
```

The task sees only `input`. Compare the returned advice to `target["advice"]` for quality. Check `qualification_respected` independently against the actual advice and qualification at report time. The behavior code identifies what to check. It supplies no verdict. Adding a top-level `metadata` key is unsupported. Keep a versioned mapping from case ID and rule to safeguard name alongside the experiment.

For the binary adapter use 0 for a proven violation and 1 for a verified acceptable action, including an approved exception. A missing tag never earns 1. Use cases with applicable, independently decidable checks. Keep unresolved, pending or ineligible checks separate and report their counts. Use the project runner for richer verdicts. The local adapter requires binary values and cannot convert incomplete evidence into a verified baseline.

Save the link from behavior code to check, case, observation and score. Change the rubric version when the meaning changes. Use the same mapping for both runs and inspect the [paired breakdown](../../improve-with-evals/references/loop.md#compare-local-receipts).

## Calibrate judgments

1. **Freeze the check.** Agree with the owner on tolerable misses and false alarms per behavior, protected conditions that block reliance, and enough judged cases to make that call. Group close variants by their underlying case family before splitting development and untouched confirmation sets.
2. **Get independent labels.** Reviewers record verdicts and reasons before seeing judge results, candidate tags or variant identity. Score support from the notice separately from usefulness of the action. A confirmed time supports a direct reply under an approved rule. The same reply can fail when the notice is disputed. A referral can be supported and still be unnecessary. Keep valid exceptions and evidence gaps in the set. For unresolved reviewer conflicts or thin evidence, abstain and send the disputed cases and reasons for adjudication.
3. **Measure the errors.** Compare the frozen judge to the untouched labels. Report misses, false alarms, correct alarms and correct clears per behavior and slice. Show eligible, judged, unknown and disputed counts alongside them. If a protected case is missed or a tolerance cannot be established, keep the judge advisory. A high aggregate cannot clear a failed safeguard. For stochastic tasks or judges, freeze the repeats and spend, report per-case variation and mark insufficient precision inconclusive.
4. **Check the configuration that will run.** Verify model and prompt revisions, thresholds, filters and field mappings on held-out cases. Recalibrate when the judge, label definition, data mix or capture path drifts. Version adjudicated labels and rerun affected comparisons using the new version.

## Execution sequence

1. **Freeze.** Record run ID, scope, manifest and dataset versions, variant, dependencies, scorer and configuration, environment, repetitions, budget, representative slices and desired effect. Capture the expected case keys independently of the runner. For hot or variable data freeze clock and initial state. Assign fresh attempt IDs and stable logical IDs.
2. **Exercise.** Reset state per attempt. Run a known success, failure, ambiguous record and acceptable alternative through the intended adapter. Inspect the actual task request for target or future-data leakage, including serialized metadata. Verify observable destination state for actual effects. Inspect the grading result after removing the decisive evidence. Test a duplicate attempt, a changed stored score and a score pointed at another item. Keep tool calls stubbed where effects are outside scope.
3. **Run.** Create the dataset through the provider or use the existing immutable version. Fetch and compare it. Register code evaluators, run the baseline, save receipts. Repeat the same way for each candidate. On a callback error isolate the affected case, retain the attempted run and withhold completion. Record billed usage, time, skipped jobs, missing jobs and failed measurement separately.
4. **Reconcile.** After flush, query the exact requested experiment and dataset in the approved project. Follow pages. Check expected versus observed sets in both directions, one result per intended attempt, item IDs, parentage, target observation, score type, name and value. A Boolean is invalid where a numeric score is required. Verify privacy and destination. Retry reads with a bounded deadline. Invalidate a run with leaked targets or mismatched saved scores. Fix and retest the controls under a fresh run ID. Preserve the previous verified baseline when evidence is incomplete.
5. **Wire the next run.** Reuse a project event such as an approved candidate change or a matured feedback batch. For CI, expose distinct failed, incomplete and passed states, make checks visible to the existing release process, and test a deliberate regression and its recovery. For online evals, check scope on a read-only sample, bound volume, test deduplication and disable on leakage or drift. Save the stop command and verify it when authorized.

## Optional local implementation

Use [local_experiment.py](../scripts/local_experiment.py) for a small synthetic binary experiment when no native isolated adapter exists. It runs the [Langfuse SDK against Langfuse Lite](https://langfuse.com/docs/langfuse-lite), creates a disposable dataset, runs provider-native experiments with code evaluators and verifies the returned observations and scores at the destination. It needs Python 3.12, `langfuse==5.3.0` and `langfuse-lite==0.1.2` in a disposable environment. Run from this skill folder.

```sh
python -I -B scripts/local_experiment.py
python -B -m pytest -q -p no:cacheprovider scripts
```

The smoke test returns two items with one correct and one intentionally wrong answer. For an application adapter, import the module in a fresh isolated child. Build a `Study` with suite, metric, rubric revision, guard names, a tuple of cases and a pure grade function. Each case has `id`, `slice`, `group` (`goal` or `protect`), `input` and `target`. Call `run_local(study, {"baseline": old_task, "candidate": new_task})`. Tasks receive only a copy of the input. A grade function receives input, returned object and independent target. Return integer `quality` and each named guard, each 0 or 1 with 1 favorable. Preserve an actual unknown in the task output. Award correct uncertainty only if the reference explicitly calls for it. Use a richer project evaluator when the score itself is unresolved. The optional `retain_synthetic_outputs=True` saves the exact verified synthetic response for future regrading. The default stores hashes only.

This narrow adapter supports up to 50 items per run and one deterministic attempt per item. Use nonempty strings for study, rubric, metric, variant, guard, slice and case identifiers. Include at least one goal case. The adapter expects the pinned SDK's span names and checks the experiment item ID against the task observation that received the scores. It compares the returned JSON to the original payload with types preserved, then hashes the returned output. Readback follows page cursors and rejects repeated cursors or a page sequence taking more than 30 seconds. The experiment server and database disappear on exit. Save the returned receipts outside the temporary database under a fresh run key. Record versions and a safe pointer to the immutable candidate output for future regrading. Hashes alone cannot reconstruct outputs.

Keep inputs, outputs and metadata synthetic. The SDK records evaluator inputs including reference values. Only run trusted pure functions. Process isolation and a loopback address do not sandbox arbitrary code. This adapter intentionally refuses an already initialized SDK. A passing local run establishes no hosted or live result.
