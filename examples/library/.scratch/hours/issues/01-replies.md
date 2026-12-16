# 01 Compare answers to visitors

Status: ready-for-agent
State: verified
Stage: improve
Revision: hours-v1
Blocked by: none
Scope: synthetic library fixtures only

[Spec](../spec.md)

## What to build

Compare the two rules on all five cases and name any case that blocks adoption.

## Acceptance criteria

- [x] H1. Both changes answer the three ordinary questions correctly. Only the rule that requires a published notice protects both the disputed and closed days.

## Verification

Run `python3 -I -B examples/library/demo.py` from the checkout. Run `python -B -m pytest -q tests/test_example.py tests/test_proof.py` to compare both modes with the saved decisions and validate their evidence.

## Evidence

- H1 | result.json | Both candidates gained two answers. The first failed the disputed case. The second preserved both protected answers.

## Comments

Closure: The comparison identifies the exact cost of trusting every notice. Test the published-only rule on independent cases before considering it for real traffic.
