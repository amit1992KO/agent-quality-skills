# Transfer from traces to evaluations

Write for the person or agent who will own the next experiment. Start with the decision the results should change, one failing example and the smallest next runnable check. Reuse the project's runner, conventions and tracker. Link existing material once. Redact private inputs, raw answers, staff identities, credentials and tool payloads.

For an end-to-end request this is the input to `build-evals`. Carry the existing quality record forward by reference, including its open disagreements. After a verified baseline, use `improve-with-evals` to choose the next benefit, test the smallest change, assess real outcomes and return gaps to tracing. A request to hand off only ends at the transfer.

## Establish what is ready

- **Inventory.** Give the owning project, host, environment, revision, current rules, provider, SDK, relevant skill and verification receipt. Name the owner or mark the role proposed. Record which paths were exercised and which are still unknown. Link the existing runner, dataset, baseline, scoring logic, review queue and release gate. Check that referenced files exist, match their revision and cover the intended cases.
- **Separate three questions.** Did the trace arrive intact? Did the application make and carry out an acceptable decision? Did the tracing skill produce a useful design? Keep independent evidence, case IDs and scores for each. A local plumbing check cannot establish agent quality. A score on an old skill cannot certify a revision.
- **Choose the first use.** Offline regression tests support a change decision. Online monitoring supports operational intervention. Prioritize the first consequential decision that can be measured now. Offline fixtures can proceed while destination verification is blocked. Mark unverified routes ineligible for trace-based scoring.
- **Confirm new policy.** Reuse confirmed judgments. Show proposed metrics, alternatives and consequences to the owner before treating them as rules. Follow the provider skill's metric and dataset approval steps. If a choice remains open, give one precise question and continue independent work.

## Leave a runnable contract

For each metric give priority, existing or proposed status, question, unit, denominator, time window, inclusion and exclusion rules, evidence source, missing meaning, threshold, harm check, owner and resulting action. State whether it is measurable now. Give the actual command or workflow and expected output for the first test. Name any operation that would consume model credits, export data or alter a baseline.

| Required handoff item | Minimum usable content |
|---|---|
| Stage agreement | Decision owner, active scope and authorization source, spec revision, ticket and criterion IDs, blockers, evidence paths, ontology version and written plan. Recheck each before implementing the next stage. |
| Next action | Recipient, what they can do without rework, which checks must hold, what remains their choice, how to observe later benefit and which language to use with them. |
| State at the decision | Link the [comparison](discovery.md#compare-machine-state-with-the-human-mental-model) by revision. Preserve machine state and source, agent-visible context and the human mental model (confirmed or inferred). Give permitted and observed transitions, independent proof of the effect or an explicit gap, the changed fact and the check it calls for. |
| Behavior | Stable code and revision, eligible unit, detection point, proof and missing rule, positive safeguard or diagnostic label, near miss, reviewer and response. |
| Dataset | Version, stable case keys, approved source, synthetic or redacted fixtures, split, eligibility, expected skips, reserved cases and who reviews them |
| Replay | Entry point, isolated project and environment, reset and teardown, dependency versions, stubbed effects, independent run key and evidence of completeness |
| Assertions | Decision ID, facts available at the time, allowed alternatives, forbidden effects, independent receipts, time limit and expected trace links |
| Scores | Distinct verdicts for delivery, decision, execution, outcome and recovery. Map item and attempt IDs to the exact observation or run. Include scorer version and deduplication key. |
| Review | Baseline and candidate on the same cases, repeat variable runs, retain prior passes, report new, persistent and resolved failures by code alongside unknowns, skips and examples. Name the reviewer, review window, stop condition and rollback. |

**Guard against false passes.** Reconcile expected cases to distinct attempts and results, including zero-event work. Missing, unreadable, late or partial evidence cannot clear a negative assertion. Complete observation with no relevant event can. A confirmed prohibited effect remains a failure even if other records are missing. Distinguish skipped, pending, unknown, failed and passed. Keep separate counts. Reject stale baseline pointers, duplicates and partial runs represented as full ones.

Prefer deterministic assertions for permissions, counts, deadlines and effects. Compare any proposed judgment model against independent human labels, including disputed examples and acceptable variation. Report both false alarms and misses. Never average away a safety failure. Document who may revise a score and what evidence supersedes it.

## Completion and transfer

1. Show one passing, one failing and one incomplete case. Demonstrate that losing the key proof changes the verdict. If linked scores are used, fetch the correct score subjects and values from the verified destination.
2. Give the receiver the exact next action, acceptance conditions, blockers and boundaries for live changes. Preserve unresolved judgments as questions. Put durable work in the project's usual location. A temporary handoff can point to it.
3. When a transfer is requested, verify the correct developer workspace and agent, deliver the brief through the project’s normal handoff mechanism and record the receipt. Check the environment and bot ownership. A bot serving end users is a separate target from the developer who changes its code. Do not send a development brief through a production user channel.
4. State what was delivered, what was executed, which outcomes have independent evidence and what remains pending. A delivery receipt establishes transfer only.
