# Resume without repeating work

Use the host's tracker, durable store and enforced access controls. If these are absent, provide a bounded manual review and say which guarantees are missing. Keep the same record across sessions. Link observations by opaque reference. Do not copy private transcripts, credentials or hidden reasoning.

## Minimum record

| Save | Example for a synthetic question |
| --- | --- |
| Project, owner, goal, workflow, item, decision | Library, librarian, plan a visit, verify hours, request 7, refer or answer |
| Trigger, source event, occurrence and arrival, revision | Correction 12, made Monday, received Tuesday, v2 |
| Step, claim, cursor, receipts and unresolved work | Reading evidence, worker A, through event 11, lookup receipt, visitor result pending |
| Definitions, eligibility and independent checks | hours-v1, disputed notices, notice ledger versus delivered version |
| Knowledge, code, dataset, evaluator and trial revisions | memory 3, checked, hours-v1, support-v1, comparison 2 |
| Authority, permitted tools, boundaries, expiry and costs | Synthetic reads only, no private context, no paid calls, end after this review |
| Evidence, outcome deadline and next owner | Dispute confirmed, no visit recorded, day 14, librarian |

Use [the ontology](../../trace-what-matters/references/ontology.md) to connect these references. Differentiate a source work item, an evaluation case and attempts. Keep the decision-time snapshot intact when corrections arrive.

## Trigger and recovery protocol

- Reuse [the existing trigger](../../improve-with-evals/references/loop.md). Prefer changed evidence to polling. Keep separate triggers and budgets for agent improvement, measurement checks and investigator review. A report cannot authorize its own rerun. For recurring work show a preview. Only after explicit authorization register one host task, read back its ID, scope, principal, timezone, next run, expiry and stop control. Verify cancellation by readback. A local timer has no cross-session guarantee.
- Validate the actor, project, target, policy revision and remaining budget outside the model on every resume. A service identity cannot inherit a person's private access. Queue ordinary input. Interrupt on revocation. Reconcile outstanding effects before continuing. Block conflicting owners or duplicate schedulers.
- Acquire an atomic claim for project, goal, review purpose, item, source event and revision. Under the claim, check for completion or an existing attempt. Ignore a completed key. On a partial attempt reread the recorded receipt. Before an authorized external effect save the intent with its stable operation ID. A crash between send and receipt requires provider reconciliation. If unresolved, pause. Never blindly repeat a message, label, model call or write.
- Persist evidence, unresolved questions and the decision before advancing the cursor. Compare source versions again to avoid losing concurrent notes. Release the claim. Use bounded retries only for safe reads or confirmed idempotent operations. Stop at the first applicable cap, missing authority, repeated failure or exhausted route. Record the blocker and next independent event. A delayed result can reopen a closed experiment's outcome review.

## Walk one example

A librarian expected a referral. The reply says 10:00. The notice ledger shows a dispute at v7. A trace with v6 points toward a stale lookup. With v7 delivered, inspect the decision rule. Without delivery evidence, recover the observation first. A retry is still one question. Even after a corrected referral, leave the visit pending. When the visit arrives, attach the receipt once and reopen any contradicted decision.
