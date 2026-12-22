# Build and use the project's ontology

An ontology records which things exist, what makes two records refer to the same thing, how those things relate and which conclusions follow. A glossary helps people use the terms. The ontology makes the relationships queryable. Keep the current tracker, domain records and provider as the authoritative sources of their own facts.

## Start with questions

1. Which decision, obligation or beneficiary does this evidence concern? Can one item span workers, revisions or attempts?
2. Which version was in force at decision time, which reached the agent and which did the person expect? Does an update replace an earlier fact, dispute it or merely arrive later?
3. For one criterion, which ticket, exact observation, rubric and score support completion? Which missing proof would leave it open?
4. If two candidates have an equal aggregate, which protected case or later outcome changes the decision?
5. Which accepted result becomes uncertain when a term, label or metric changes? What work should reopen?

## Define identities and constraints before collecting more data

Start with the project's glossary and decisions. Have the domain owner settle ambiguous meanings using contrasting cases. Record a stable concept ID, definition, example, exclusion, source, status, applicable period and replacement rule. Record each important relation with direction, cardinality, identity authority, permitted values, missing meaning and a counterexample. Keep unconfirmed terms in a proposed revision. A statement in a log is evidence about a claim. It may be stale or wrong.

The [OWL starter](../assets/quality.ttl) and [SHACL checks](../assets/quality.shacl.ttl) cover specs, work, evidence, runs, scores and decisions. Reuse the project's ontology first. Extend it with the actual business objects, actors and obligations needed to answer the questions. For example a promise, source amendment and draft are distinct. A confirmed amendment can supersede a date. A disputed change cannot establish a new one. Preserve the old record.

Keep the [state comparison](discovery.md#compare-machine-state-with-the-human-mental-model) in the versioned quality record. Link the decision to its source history, inputs, permitted transition and observed effect using the project's terms. A person's prediction is a claim with its own source and confirmation status. On a ticket, populate `aq:state` from the execution field `State` (for example `verified`). Keep the triage field `Status` (for example `ready-for-agent`) separate. Check that each expected verified ticket appears in the proof query. A business state such as a disputed notice belongs to its own record.

In this model each stage points to its reviewed spec with `aq:specifiedIn` and each ticket to its history with `aq:trackedIn`. Give each document a versioned reference and digest. Use `aq:alignment` for confirmed or proposed scope. Link the unmeasured outcome to the ticket that would resolve it with `aq:awaits`. Require a typed, confirmed stage spec linked to its reviewed document before closing a ticket. Each review compares distinct runs with the same population and rubric. Validate the graph first, then run [the proof query](../assets/check-proof.rq) and compare it with an independent list of expected criteria. No returned rows means no matching proof. A file digest detects drift relative to a reviewed snapshot. It cannot establish agreement.

## Implement and check it

- **Tracing** records the source system and version for each term and joins event, action and effect by stable keys. Do not collapse a business object into a provider trace ID. Link each consequential decision to its recipient, enabled next action and prerequisites. Keep a versioned behavior definition separate from individual findings. Each finding ties one definition to a decision, a verdict, its evidence and the affected next action. Keep communication preferences outside the behavior graph.
- **Evaluation** adds the frozen population, case, attempt, rubric, observation, evaluator and exact score subject. An absence of triples does not prove a negative. Reconcile against an independent manifest and require known coverage for absence checks. Map a finding to an evaluation case and the matching check. Use the observation and score to test it independently of the original tag.
- **Improvement** compares like populations and rubric versions. Link the competing runs, observed gains, harm, reviewed decision, independent outcome, time window and feedback that reopens the affected spec. Avoid promoting a proxy into a business result.

Use `ontology-engineering` when available. Inspect the active store before loading. Use an isolated project or a clean named graph. Validate Turtle, load, inspect counts, lint, run SHACL and test each competency question with SPARQL. Treat skipped constraints, zero matching subjects or unresolved imports as gaps. Test a deliberate violation. Keep the versioned schema, constraints, mappings, query results, provenance and a rollback snapshot. Validate the saved copy. Never overwrite another project's active data.

When loading inline Turtle, confirm the store contains exactly the intended version by comparing the expected counts and identifiers. Inline loading can add to earlier triples. A repeated observation with two digests can indicate mixed snapshots. Use a fresh isolated store or the versioned project graph and repeat validation.

If the server is unavailable, keep the same files and run local RDF, SHACL and query checks when available. State which checks actually ran. For an existing ontology compare changes, list affected criteria and fixtures, and require the domain owner's decision for changed business meaning. Use the same terms in the plan and ticket text. Derived graphs are rebuilt from source records. Keep secrets, customer data and raw transcripts out of the graph.

## Recover a decision across sessions

Give the operational item an ID from its source system. Keep retry IDs, feedback IDs and outcome IDs separate. Link the goal to the capability, workflow and item, then the item to each decision. Link a decision to the runs that supplied its observations. A correction can address several decisions. Record source, event time, arrival time, authority and effective revision separately. Snapshot only what could have been known at each decision into a versioned evaluation case. The outcome stays outside agent input.

Use [the history query](../assets/history.rq) for decisions with a scored replay and verified criterion. Count distinct related runs and recorded outcomes per item and criterion. Zero recorded outcomes leaves benefit unknown. Compare the result to the independent work list to find omissions. Keep incomplete items visible outside this inner join. A missing row can mean a broken link, an untested case or pending review.

Use [decision details](../assets/decisions.rq) to inspect each supporting identifier and see which decisions a single feedback item addresses. These rows can repeat a visit. Count distinct outcome IDs in the summary.
