# Stage title

Status: needs-info
Revision: <stable revision>
Owner: <decision role>
Scope: <design, local, staging or live>
Alignment: proposed
Authority: <decision source, or decision still needed>

## Problem Statement

Which outcome matters to whom, and what is uncertain today?

## Solution

Decision, chosen unit, example of acceptable work, better example, harmful shortcut, alternative and trade-off.

## User Stories

Who needs to do what with the result? Include an exception.

## Implementation Decisions

Trace, case, outcome and term IDs. Scope of changes. Prior versions and ordering. Permissions, cost cap, rollback and boundaries that remain unchanged.

## Testing Decisions

- S1. Given the starting state, when the trigger occurs, state the observable result, the independent evidence, the deadline and the contrasting failure.

## Out of Scope

List the unresolved authorizations or adjacent work excluded from this stage.

## Further Notes

Link the quality record, ontology revision, plan diagram, tickets and next decision. Append material revisions with reasons.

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
