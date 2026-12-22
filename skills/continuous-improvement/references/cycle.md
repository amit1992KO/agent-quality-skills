# Repeat a review without repeating work

The host owns scheduling, stored state and permissions. If it lacks one of them, do a single manual review and say what's missing.

## What to save

| Save | Example |
| --- | --- |
| Goal, owner and the piece of work under review | Plan a visit, librarian, request 7 |
| What triggered it, when it happened and when it arrived | Correction 12, made Monday, received Tuesday |
| How far you got | Read through event 11, visit result pending |
| Versions of the agent, goal file, cases and graders | `checked`, plan 001 |
| What you may touch, until when, at what cost | Read-only, this review, no paid calls |
| The decision, its evidence and who acts next | Dispute confirmed, check the visit on day 14, librarian |

Point to private records by an opaque ID. Leave conversations, credentials and hidden reasoning out.

## Choose what starts the next review

- **Now.** "Improve this" means one review in this session.
- **On a change.** Prefer an event: a new version, a batch of corrections, or a result whose waiting period has ended.
- **On a clock.** Use the project's own scheduler, and only when the user asks for it. Show them the job first. After creating it, read back its ID, next run and stop command. Keep one scheduler.

A timer decides when to look. It never gives permission to act.

## Survive interruptions

1. **Claim the work** by goal, item, event and version before starting. If it's finished, skip it. If it's half done, continue from the saved step.
2. **Save the intent before any outside effect**, with an ID that stays the same on retry. After a crash, ask the other system what happened before trying again.
3. **Save the decision before moving on** to newer events. Then release the claim.
4. **Stop** at the first missing permission, spent budget or repeated failure. Record the blocker.

## One example

A librarian expected a referral, but the reply said 10:00. The notice history shows a dispute at version 7. If the agent received version 6, the lookup was stale. If it received version 7, look at the decision rule. If nobody recorded what it received, fix that first. A retry is still one question, and the visit stays pending until someone records it.
