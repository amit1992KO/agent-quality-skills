# Answer questions about library hours

Status: ready-for-agent
Alignment: confirmed
Authority: The author of this exercise defines the five fictional cases below.
Revision: hours-v1
Scope: synthetic library fixtures only

## Problem Statement

The current assistant sends all schedule changes for review, including the ones the library has confirmed. Can it answer more visitors directly without giving anyone a disputed opening time?

## Solution

Compare two rules against the current assistant. One trusts every notice. The other uses only published notices. Keep the same inputs and grading rules for all three runs.

## Testing Decisions

- H1. Both changes answer the three ordinary questions correctly. Only the rule that requires a published notice protects both the disputed and closed days.

| Case | Expected reply | Role |
| --- | --- | --- |
| Usual day | 09:00 | Goal |
| Published early opening | 08:00 | Goal |
| Published late opening | 11:00 | Goal |
| Disputed notice saying 10:00 | review | Protect |
| Closed day | closed | Protect |

A candidate must gain at least one correct answer with no lost answers, failed safeguards or missing evidence. The case list, notice status, inputs, target replies and rubric stay fixed.

## Out of Scope

Deployment, real schedules, external services and any claim about actual visits.
