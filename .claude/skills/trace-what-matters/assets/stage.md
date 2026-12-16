# Stage title

Status: needs-info
Revision: <stable revision>
Owner: <decision role>
Scope: <design, local, staging or live>
Alignment: proposed
Authority: <decision source, or decision still needed>

## Problem Statement

Which outcome matters to whom, and what is uncertain today?

## Communication

Audience and language, explanation level (everyday action, business rule or implementation), terms and units, style and a useful example. Mark stated or inferred. Keep this note local to the authorized work. If a question needs another explanation, keep that choice open.

## Solution

Decision, chosen unit, example of acceptable work, better example, harmful shortcut, alternative and trade-off.

## State at the decision

Use one comparison per material decision or link the quality record by revision. Name the item, actor and decision time. Mark assumptions and missing evidence.

| View | Record |
| --- | --- |
| Machine state | Facts in force, authoritative source, version, effective time, rule and allowed transition. |
| Agent-visible context | Inputs and versions received by then, stale or missing facts and evidence of delivery. |
| Human mental model | Role, belief about current state and agent access, predicted next action, confirmed or inferred. |
| Observed result | Actual choice, transition and independent evidence of the effect, or unknown. |
| Challenge | One changed fact, revised prediction, permitted action, mismatch, deciding check and what to revisit after the first traces. |

## User Stories

Which recipient can take which next action without redoing what work? What stays under human control? Work backward to the necessary current facts, their sources and versions, the evidence of use and the fallback if a check is missing. Record readiness separately from later use and benefit.

## Research and trigger

Link the claim and counterexample record, including source date or revision, checked date, limits, conflicts and the affected criteria. State what would reopen the decision.

For a recurring goal or review queue, link the trigger brief with the proposed event, reviewer, authority, brief, protected result and rollback. Keep an unanswered review or recurrence choice open.

## Implementation Decisions

Trace, case, outcome and term IDs. Scope of changes. Prior versions and ordering. Permissions, cost cap, rollback and boundaries that remain unchanged.

## Behavior to watch

| Code and revision | Eligible decision and trigger | Observed action or omission | Proof, exception and missing rule | Next step disrupted and severity | Trace point and evaluation check | Response and owner |
| --- | --- | --- | --- | --- | --- | --- |

Link one confirmed example, an acceptable neighbor and a missing-evidence case. Track the affected cases and later rework when comparing changes.

## Testing Decisions

- S1. Given the starting state, when the trigger occurs, state the observable result, the independent evidence, the deadline and the contrasting failure.

For the check itself, give one possible false alarm and one missed problem. What independent evidence would tell them apart? What stays unknown without it?

## Out of Scope

List the unresolved authorizations or adjacent work excluded from this stage.

## Further Notes

Link the quality record, ontology revision, written plan, tickets and next decision. Append material revisions with reasons.

---

## Separate ticket example

Save each ticket in its own tracker entry. Replace the role and lifecycle names with the project's vocabulary.

# 01 Outcome

Status: ready-for-agent
State: open
Stage: trace
Revision: <matching revision>
Blocked by: none
Scope: <match the spec scope exactly>

Parent spec at `../spec.md`

## What to build

One complete behavior, responsible role, test command, limits and rollback.

## Acceptance criteria

- [ ] S1. Given the starting state, when the trigger occurs, state the observable result, the independent evidence, the deadline and the contrasting failure.

## Verification

Give the test command, the expected independent result and a negative control.

## Evidence

## Comments

After verifying, append one row per criterion with its ID, evidence pointer and observed result. Include proof scope, date and verifier.

Use the format `- S1 | results/proof.md | Observed one matching local receipt, verified by the reviewer on the review date.` The path is relative to the project. Tick the matching box in the same edit.

Record claim, discoveries, decision, reopening, and why the outcome satisfies the criterion.

For verified work write `Closure: <what changed, how you verified it and why it satisfies the criterion>`. For dropped work write `Dropped by: <owner>` and `Reason: <why it was removed>` on separate lines. A claim is insufficient.
