# Use the project’s existing loop

The unit of a cycle is a decision about one proposed change. A clock merely decides when to look again. Use one responsible runner for the same work. Reuse its project tracker, history and concurrency control.

## Choose the trigger

- **Now.** For “improve this” run one bounded cycle in the current session, including the actual comparison if authorized. Avoid creating a scheduled job for a single request.
- **On change.** Prefer the existing evaluation pipeline for a candidate revision. Use an existing event or task for a new owner judgment, a review batch or a matured outcome. If defining a new recurring workflow, use the trigger, checkpoint and decision brief from Matt Pocock's `loop-me` approach where available. Save a workflow in the project's usual location.
- **While a session is open.** If periodic work is requested and supported, use Claude Code’s [bundled /loop](https://code.claude.com/docs/en/scheduled-tasks). For example, `/loop 30m Run one bounded review from workflows/improvement.md. Skip unchanged inputs. Stop the task at the workflow's stop condition.` Replace the interval with the agreed one. Save the returned task ID, verify it is listed, and cancel that specific job at completion. An open session loop cannot guarantee unattended service.
- **Across sessions.** When ongoing checks are requested, use the existing project automation, a [Codex scheduled task](https://learn.chatgpt.com/docs/automations?surface=app) or the project's installed scheduler. Use the host tool for the selected project and verify the returned job, next time, timezone and stop control. Prefer one scheduler. Do not silently create paid work, auto-merge, contact people or start an indefinite schedule.
- **To finish a defined change.** If the harness offers goal mode, give it the objective, evidence required, budget and stop rule. A deadline for business outcomes belongs with the review trigger. Avoid polling a result that cannot mature yet.

## Run one cycle

1. Resolve the project and latest accepted version. Read experiment history and feedback since the last cursor with a small overlap for late arrivals. Use a durable event ID and source revision to deduplicate. Revisit pending results whose deadlines passed. A changed outcome on old work can be new evidence.
2. Use the project's single-run lock or an atomic claim for the same event batch, candidate, dataset and rubric. Skip a completed key. Resume a partial run from existing IDs. If nothing changed and no outcome matured, exit quietly.
3. Reopen the current stage spec and its [workflow](../../trace-what-matters/references/stage-work.md). Confirm the authority, ticket, dependencies, ontology revision and plan for this cycle before changing anything. A scheduled check by itself never approves a change. Apply the skill's selection and evidence rules. Use provider `user-feedback` for collection, `error-analysis` for reviewed failure patterns and `judge-calibration` for grader drift. Use `diagnosing-bugs` for a reproducible fault. For a positive capability use established design or implementation skills and `tdd`. Run `build-evals` against the existing suite. Before merge use the project's normal review path.
4. Persist the decision, proof and unresolved items **before** advancing the feedback cursor. Retain the previous accepted revision and next outcome date. On a crash retry the read or resume by run ID. Never duplicate an external action, label, notification or model call merely because the receipt is missing.
5. End at the agreed gain, harm threshold, cost or attempt cap, expired authorization, an unresolved owner decision or a missing prerequisite. Failure to improve twice means revisit the hypothesis before another attempt. Halt recurring work at the agreed end point, and verify cancellation. A new review window requires new evidence.

A useful decision brief fits in five lines. State the beneficiary and change, counts for the same population, a gained and a harmed or unresolved example, the action taken, and when the outcome will be checked. Include one link to details.

## Compare local receipts

Prefer the native experiment comparison when it checks equivalent conditions. The optional [compare_runs.py](../scripts/compare_runs.py) reads two verified receipts from the local `build-evals` adapter.

```sh
python -I -B scripts/compare_runs.py BASELINE.json CANDIDATE.json --minimum-gain 2
```

Choose the minimum **count** before the run for the fixed sample. Each receipt must identify schema version 1 with a JSON integer. The script checks versions, case sets, group and slice assignment, unique attempts, score identities and the same rubric. The CLI rejects duplicate JSON keys. Retained synthetic outputs must match their recorded hashes. A guard failure, protected miss or prior quality loss rejects. Missing score values keep the comparison inconclusive. Only goal cases count toward the improvement numerator. `promising` exits 0, other valid decisions exit 1, and malformed or incomparable evidence exits 2. An offline result never authorizes promotion.

Read `by_guard` using the reviewed mapping from each positive safeguard to the behavior it detects. For each safeguard the report names the affected cases. `introduced` means 1 to 0, `persistent` means 0 to 0 and `resolved` means 0 to 1. Inspect `baseline_failures` and `candidate_failures` alongside `baseline_unknown` and `candidate_unknown`. A known failure facing an unknown stays visible without implying a change. A case may violate several checks. Count distinct case IDs when describing overall impact. Follow each case back to the matching receipt and its score subject. Confirm the next action got easier using independent evidence.

Use this narrow rule for small deterministic diagnostic studies. Inspect case details before relying on a reported gain. The script trusts the source receipts and declared version labels. It cannot establish external validity, replace a calibrated judge or recover outcomes omitted upstream. Use project-native paired analysis with repeated trials and uncertainty for stochastic workloads.

## History to preserve

Link each cycle to its predecessor. Record the feedback source and resolution, population and version, measure definition, eligible and matured counts, numerator, unresolved work, slice changes, cost, evidence links, hypothesis and mechanism, effect threshold, harm limits, experiment and release revisions, decision, reviewer, rollback and next trigger. Keep original records and append later outcome evidence. Distinguish run date, release date and outcome window. A new data mix or scoring definition starts a different series unless bridged against a stable reference.
