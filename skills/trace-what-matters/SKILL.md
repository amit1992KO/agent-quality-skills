---
name: trace-what-matters
description: Experimental. Use when an AI agent or bot did something wrong and someone asks why, before adding any logging or tracing to an agent, even a small change, or when runs or scores are missing from LangSmith, Langfuse or OpenTelemetry. Finds or records what the agent saw, decided and did.
---

# Trace what matters

> **Experimental.** In our tests, a large model traced decisions as well without this skill. Use it as a checklist, and tell the user that if they rely on it.

Capture the few facts that change a judgment. A trace that records everything and leaves out the version of the rule the agent read can't explain anything.

Two questions stay separate: **did the record arrive, and was the decision good?** A bad answer, faithfully recorded, is a good trace.

Start read-only. Setting up or changing tracing needs a request for it, and sending data to a hosted service needs the owner's approval.

## 1. Find what already records something

Follow one piece of work from the process that runs it to the last place someone can read it: logs, job history, database rows, a tracing service. Read the project's code and settings, and note names only, never secret values. Say what you verified and what you inferred. A library in the dependency list proves nothing about what arrives.

Prefer an existing record over a new one. [Find the platform and prove delivery](references/delivery.md)

## 2. Choose the decision

Take one choice that costs someone when it's wrong. Use the checks in `quality/goal.toml` if they exist. Otherwise ask what they had to redo last time.

Say what counts as **one** piece of work. A request, a retry and a delivered message are three different things. A retry is not a second customer.

## 3. Compare three views at the moment of the choice

| View | Question |
| --- | --- |
| **What was true** | Which facts and rules were in force then, and in which version? |
| **What the agent received** | Which of them reached it, and how old were they? |
| **What the person assumed** | What did they think the agent could see, and what did they expect it to do? |

The mismatch tells you what to fix:

- The agent received an old version. Fix the data.
- It received the right facts and still chose badly. Fix the instructions or the agent.
- The person assumed it had something it never gets. Fix the access or the expectation.
- Nobody recorded what it received. **Fix that first.** Don't guess at the cause. Open with what isn't known yet, not with the likeliest explanation.

A record written later can't show what was true then. "It's in the database now" doesn't mean the agent saw it.

## 4. Write down what to capture

For each choice, list the smallest set of facts that would tell two explanations apart. Give one line to each:

| Fact | Where it's captured | Joined by | If missing |
| --- | --- | --- | --- |
| Version of the notice the agent read | Result of the lookup call | Request ID | Can't tell stale data from a bad rule |

Then check the design:

- **Capture it before the moment passes.** Record what the agent read when it read it.
- **Give each thing its own ID:** the work, the attempt, the action and the effect. Link them. Never link by time alone.
- **Record deciding not to act.** Silence and a missing record look the same later.
- **Confirm effects at the destination.** "Request sent" isn't "order placed". After a timeout, look before trying again.
- **Leave out private text by default.** Allow named fields and drop the rest before anything is sent. Point to restricted records by ID.
- **Drop any field** that wouldn't change a judgment, a diagnosis or an action.

## 5. Prove it on invented data

Send one good run, one run that breaks a rule and one with a record removed on purpose. Read all three back from the destination, not from the sender. Compare the IDs you expected with the ones you found.

**Done when** the good and bad runs both arrive complete, the missing record is noticed, and a private marker you planted didn't get through. If you can't reach the destination, say which part is unverified.

## 6. Hand over

Lead with one sentence: what you can now explain, and what you still can't. Then give the captured facts, where to look them up, the gaps, and how to turn it off.

If the facts now make a check judgeable, go on to [build-evals](../build-evals/SKILL.md). To say something **never** happened, you need a list of all the work that should have been recorded, from a source other than the traces.
