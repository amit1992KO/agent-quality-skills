# Specs and tickets that point to evidence

A small workflow for one person, or a person and an agent, working from Markdown files. Every requirement gets an ID, one ticket and a file that proves it. A script checks that nothing fell out along the way.

Use your own tracker if you have one. The habit matters more than the format.

## 1. Agree before building

Write a short spec. The [template](template.md) has the fields.

- **What should get easier, and for whom?** Give one good example, one better example and one shortcut that would do harm.
- **What has been decided, and by whom?** Mark anything unconfirmed as `Alignment: proposed`. An agent can't approve its own plan.
- **What must be true when it's done?** Give each requirement an ID and something a person can observe. Say how it could fail.
- **What is out of scope?** Include spending, live data and publishing.

Look up the facts first and link them, with the date you checked. Then try to break the plan once, with a counterexample.

## 2. Split it into tickets

Each ticket delivers one thing that can be shown working. Copy its requirements word for word from the spec. Name a blocker only if the ticket can't be tested safely without it.

```text
.scratch/<feature>/spec.md
.scratch/<feature>/issues/01-<name>.md
```

Write requirements as `- S1. What must hold.` in the spec, and `- [ ] S1. What must hold.` in the ticket.

## 3. Check it

```sh
python3 tracker_check.py --root <project> --feature <feature>
```

| It reports | Why it matters |
| --- | --- |
| A requirement that isn't in any ticket, or changed on the way | Work nobody will do |
| A requirement written as a heading, table row or numbered line | It would have been skipped without a word |
| A ticked box without an evidence file, or a file that doesn't exist | A claim without proof |
| A ticket marked verified with open boxes or no closing note | It isn't finished |
| Work started before the spec was agreed, or before a blocker was done | Likely rework |

The script checks that proof is **there**. A person still has to check that it proves the point.

## 4. Close with how and why

Add one line per requirement under `## Evidence`: `- S1 | path/to/proof | What you observed`. Then write `Closure:` with what changed and why that meets the requirement. If you drop a ticket, write `Dropped by:` and `Reason:`.

A plan can't close a ticket about running software, and a test on invented data can't close one about real results. If the requirement changes later, move the old closing note into the history and reopen the ticket.
