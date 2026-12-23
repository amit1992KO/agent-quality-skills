# Connect decisions, evidence and results

A glossary helps people use the same words. An ontology lets you ask questions across them, such as "which decisions relied on a rule we have since changed?" Your tracker, database and tracing service stay the source of their own facts. The graph only links them.

Most projects don't need this. Start here when you can name a question that no single tool answers.

## Start with questions

1. Which version of the rule was in force, which one reached the agent, and which did the person expect?
2. For this requirement, which ticket, output and score support calling it done?
3. If a term or a score changes meaning, which accepted results become uncertain?

## The files

| File | What it does |
| --- | --- |
| [quality.ttl](quality.ttl) | The terms: specs, work, evidence, runs, scores and decisions |
| [quality.shacl.ttl](quality.shacl.ttl) | Rules a valid record must meet, such as "a closed ticket has evidence" |
| [check-proof.rq](check-proof.rq) | Lists requirements with complete proof. **No rows means no proof.** |
| [history.rq](history.rq) | Decisions with a replayed test, counting separate runs and real outcomes |
| [decisions.rq](decisions.rq) | The records behind each row of the history |

[The proof example](../exercises/proof.ttl) connects one requirement from the library example to its ticket and result. [Its tests](../../tests/test_proof.py) validate it, change a file, remove a link and check that each fault is caught.

## Rules that prevent wrong answers

- **Settle meanings with the owner first**, using two cases that look alike and are judged differently. Keep unconfirmed terms marked as proposed.
- **Keep different things apart.** A question, a retry and a visit are three things. Three runs aren't three customers.
- **Don't overwrite history.** A newer fact replaces an older one from a date. Keep the old one, or you can't tell what was known at the time.
- **A missing row proves nothing.** Compare the results with an independent list of what should be there.
- **A matching file hash shows that a file hasn't changed.** It doesn't show that anyone agreed with it.
- **Leave out secrets, customer data and raw conversations.** Store IDs that point to them.

## Check it

Validate the files, load them into an empty store, compare the counts with what you expect, then run the rules and each question. Break one record on purpose and confirm it's caught. Loading adds to what is already in the store, so never load into a graph another project uses.
