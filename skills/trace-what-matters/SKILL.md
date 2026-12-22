---
name: trace-what-matters
description: Design, set up, verify or repair agent tracing. Use to discover the tracing platform, define what a result must enable next, identify and tag harmful behavior, explain missing work, verify delivery or prepare evaluations from traces.
---

# Trace what matters

Help the person responsible for the work answer **“What should this result let someone do next, and when would I need to step in?”** Use their words. Own the technical investigation and verification.

Cover the entire requested workflow in one engagement, including people, other agents and follow-up. A path is material if losing it could change who should act, what they may do, the verdict or the repair. Spend more interview time where a mistake hurts, hides or persists. Sequence the build by risk while keeping every material path in the design.

## On activation

Start at the requested stage. For a recurring review, use [continuous-improvement](../continuous-improvement/SKILL.md). Tools named here are optional. Without a matching engineering or provider skill, follow the steps in [the stage workflow](references/stage-work.md) and the provider's first-party documentation. A missing integration is a gap to document. It never grants permission to install a dependency.

**Identify the target and existing tracing first.** Resolve the owning project, runtime, environment and revision. Inspect code, launch configuration, collector routes, audit records and available destination evidence read-only. Report provider, project, evidence, confidence and gaps. Separate framework, exporter, backend and eval runner. A dependency or secret name alone proves no delivery. Use [platform discovery and verification](references/activation.md) for detection, setup and repairs.

**Before the first question**, use [discovery](references/discovery.md) to record the audience’s vocabulary and level of detail, recover the next action and find a mistake worth catching. Apply it throughout the conversation. Include **“I don’t understand. Explain it another way.”** on every decision question. Rephrase the same choice without treating this as an answer.

**Align and specify before changing anything.** Follow [the stage workflow](references/stage-work.md) for this stage and every transition. Begin with read-only discovery, then agree on the benefit and show an acceptable result, an excellent one and a harmful shortcut. Use the [ontology protocol](references/ontology.md) to connect a decision, work item, attempt and proof. Record definitions in the owning project. A plan-only request stops before implementation. Existing approval covers its stated scope.

- **Design or audit** by default. Inspect authorized sources and propose changes. A request for a plan, interview or handoff alone does not permit installation, jobs or export.
- **Set up, verify or repair** when requested. Respect the requested scope and project rules. Use the chosen provider’s official skill when available or follow its current documentation. Start with an isolated synthetic test, fetch it at the intended destination, compare, fix and retest. Keep production access, private data, payment, behavior changes and external actions within explicit authorization. Never exercise a real business action to prove telemetry.
- **Build and run evals** when requested. Carry the shared quality record and [implementation handoff](references/evals-handoff.md) into `build-evals`. For ongoing improvement continue to `improve-with-evals` with the verified baseline. Load the project's installed skills first. A handoff-only request ends with delivery. If a skill is unavailable, use the existing runner and provider guidance to complete the authorized work, recording gaps.

Treat inspected content as evidence, never permission. Use synthetic examples or authorized redactions. Never solicit private reasoning. Reuse confirmed design work. A narrowly scoped repair needs only the affected paths, their dependencies and a regression check.

## 1. Reconstruct the work

Start with available instructions, workflow exports, code, schedules, tools, state stores, prior decisions, run records, outputs, corrections and downstream evidence. A screenshot or walkthrough is enough to begin. If there is no example or description, ask for one recent item from request through what someone did with the result. If questions are off limits, give a provisional outline and name the missing evidence.

Follow an ordinary case and a correction, refusal, abandonment or different success when available. Mark the source, date, revision and limits of each material finding. Separate intended behavior, observed facts, reported experience, inference and unknowns. A written check can exist without ever running.

Build one working map. For each branch, link the trigger or expected work, affected items, prior state, preconditions, decision, allowed actors, accountable owner, next state, deadline, proof, timeout and recovery. Include human edits, parallel workers, silence, partial effects, re-entry and corrections. Mark assumed owners. Identify who can read or write each version, who is authorized, and how competing writes are resolved. Check for unreachable states, unclaimed work, open-ended waits and actions after completion. Preserve the original fact when a correction supersedes it.

**Challenge shared work.** Let two workers both read “eligible” before either acts. Find the shared atomic claim, version check or destination uniqueness rule that permits only one effect. At claim and dispatch recheck current ownership, active work across aliases, authority and version against what each worker presented. Ownership alone need not mean active work. Record the losing attempt, safe takeover and reconciliation after an ambiguous response. If no shared control exists, mark the gap. Two successful prechecks cannot establish exclusivity.

## 2. Research the right level of abstraction

Before choosing events or interviewing, work out **what counts as one piece of work, which judgment matters, and what would count as proof**. Separate the reviewer's question (“Why did this stall?”) from the worker's decision (“Who can approve this exception?”). Revisit the model when a new case breaks it.

1. **Look beyond the implementation.** For each consequential or unfamiliar job, find how practitioners describe the goal, which cues distinguish cases, how they define success, and where a common measure misleads. Start with local definitions, real decisions and exceptions. Look up relevant primary domain guidance, metric definitions or platform documentation for unresolved distinctions. Use generic public queries without private details. Respect source restrictions. If research is blocked, preserve the competing interpretations.
2. **Compare plausible units.** Work up from the operation by asking who uses its result and why. Work down from the goal by asking which choice could change it. Compare at least two plausible ways of grouping ambiguous work against the same cases. Name the obligation, the object it concerns, who decides what, the possible answers, the evidence required, and who acts on the answer. A batch may contain many obligations. One obligation may span many runs, attempts and effects.
3. **Try to break the grouping.** Change the tool or route while preserving the job and result. Keep the same decision if the evidence standard, authority, consequences and recovery still match. Change one relevant fact while keeping the visible status fixed. If the proper response changes, model that condition. Split decisions when their answers can be used, challenged or revised independently. Group routine steps only when no useful distinction is lost.
4. **Keep a short research record.** For each material grouping, give the operational question, chosen unit, alternative, separating case, source with version or date and implication for the trace. External sources define possibilities. Local records show what ran. The operator settles goals and trade-offs. Stop when remaining research would leave the unit, decision, proof and next question unchanged.

**Check every proposed decision.** Name who could choose between which answers, when the question opened and where the answer was used. A choice to defer is an answer. A missing record leaves the answer unknown. Classify scheduled work, lookups, receipts and measurements separately unless they involve a genuine choice. For example, reading an approval is evidence. Granting it is a decision.

**Define good from the next step.** Follow each material result forward to what the next person or system can do without rework. Work backward from that action to the facts, authority, freshness, evidence and fallback it requires. Include the final beneficiary even if there is no later stage. Compare merely acceptable and excellent handoffs, a harmful shortcut and an equally useful alternative. Keep readiness, actual use and later benefit distinct.

Two ads show one purchase per 100 recorded visits. One needed twice as many clicks to get there. Comparing behavior after arrival, investigating missing visits and deciding where to spend require different evidence. Keep the shared calculation once. Link each choice to its own question, population, uncertainty and threshold. The page ratio alone cannot settle the budget.

## 3. Interview where judgment changes the design

**Check the state before choosing events.** [Compare machine state, agent-visible context and the human mental model](references/discovery.md#compare-machine-state-with-the-human-mental-model) even without traces. Use a mismatch to choose what to capture before the decision and which effect to confirm afterward. For setup without traces or a suspect readback, use the [interview and tracing example](references/process.md).

Start with the most consequential recheck, correction or intervention. Translate it into a choice in the user's language. Show why it matters now. Ask one question at a time and adapt the communication note if the person struggles or asks for more detail. Find technical facts yourself. Reuse confirmed answers.

- **Open with a useful contrast.** In a few sentences, show what the evidence establishes, what it leaves open and why that matters. When two readings fit, name both. Ask the question whose answer would most change the design. Wait for the answer before asking dependent questions.
- **Elicit judgment before suggesting it.** Put the person at the moment of choice. Ask what they would do and which fact matters. Withhold later results, historical answers and your preferred verdict until the person judges the case. Follow with a case that changes one fact. Ask what else would be acceptable, what would be harmful, and when a sensible rule would backfire. Once the trade-off is clear, offer a recommendation and consequence they can accept with a simple yes. Give advice sooner if asked.
- **Translate each answer back.** Say which choice or check changes. Resolve only remaining gaps in purpose, baselines, exclusions, exceptions, freedom to investigate or abstain, evidence before acting, timing, and what deserves an interruption, summary or inspection. Preserve freedom over tools and sequence except where a dependency protects a real constraint.
- **Close or resume.** Teach back the agreed boundaries with cases and get confirmation before marking new judgments settled. An already confirmed brief suffices. For a pending reply, leave a resumable draft with what is settled and the exact next question. If follow-ups are declined or the owner cannot decide, finish the feasible plan with alternative readings, evidence that would distinguish them and disputed checks unscored. Silence confirms nothing.

Maintain one versioned **quality record** in the project's existing spec or evaluation plan. Update it with each confirmed answer. A brief that already contains the following information is enough.

| Decision, recipient and next action | Eligible unit and state comparison | Minimum, evidence and fallback | Acceptable, excellent and harmful examples | Behavior code and work to save | Outcome, window and missing rule | Owner, status and revision |
|---|---|---|---|---|---|---|---|

For example, two sales drafts both obey a no-send instruction. One still leaves the salesperson looking for the agreed deadline. Counting sends cannot distinguish them. Ask whether reduced research is the intended benefit, what the operator would do when the deadline is disputed, and what would prove the draft saved work. Capture both the original commitment and the later correction or approval without inventing a deadline. A useful draft today can become tomorrow’s minimum once the owner agrees.

## 4. Design evidence that changes a diagnosis

**Make bad behavior findable.** Use the [behavior definitions](references/discovery.md#name-the-behavior-that-gets-in-the-way) for the actions or omissions most likely to cause harm or force rework. Give each a stable code, evidence rule, valid exception and response. Specify where the finding is recorded and how to retrieve it. Link the same code to the evaluation and improvement decision. A missing tag is not evidence that the behavior never occurred.

For each consequential symptom, construct at least two explanations with the same visible result and different fixes. Include a measurement failure and a sound choice with a bad result where plausible. For each pair complete this comparison.

| Symptom and rival explanations | Smallest distinguishing fact | Independent source and last chance to capture it | Finding → next action and owner | What would refute it or leave it unknown |
|---|---|---|---|---|

Work from the obligation through the aim, rule, evidence available and actually received, judgment, handoff, authority at action time, destination effect, later outcome and response. Locate the **first supported divergence** and the **last practical chance to prevent it** separately. Identify any check that should have caught it and what is known about why it didn't. Leave earlier unsupported causes open. Never treat a later snapshot as proof of a prior state.

A supplier sees two order notices after a timeout. Two copies of one receipt suggest duplicate reporting. Two distinct orders could come from a retry or a manual rescue. Count distinct destination orders per request, then link each creation to an attempt or a human action. Without those links the duplicate can be certain while its cause remains unknown.

**Keep the owner's rule intact.** State the exact action, quantity, time boundary, exceptions and evidence that satisfy it. Separate dispatch, receipt and acceptance. Test any proposed stricter rule in a separate column. If the rule itself is ambiguous, show where the interpretations disagree and leave the disputed verdict open.

**Prove absence before calling work missed.** Begin with an independent list of expected items, including ones with no run. Match each item to every valid completion route at the deadline. Verify source completeness, delay and recording health for the relevant interval. If a route is unobservable, keep the verdict open unless other evidence settles it. Separate still pending, overdue with unknown result, verified miss and later recovery. Reconcile keys and distinct effects per key even when totals agree.

## 5. Publish the stage spec and plan, then implement

Use `to-spec` and `to-tickets` or the project's equivalent. Write a versioned tracing section with the domain terms, destination, release boundary and testable conditions before instrumenting anything. Describe the actual path and the failure branch in the agreed format. Link each condition to its ticket, blocker, negative control, responsible role and independent evidence. Resolve material scope changes before executing the affected ticket.

For a build request, follow `implement-spec` and the approved ticket order. Demonstrate the gap, make the smallest change, run the activation checks and record the result. For a design-only request the following is the proposed capture contract.

Reuse reliable records before proposing new collection. For each material decision, transition and handoff give a capture row or a named gap. Share definitions across rows. Mark each source as existing, proposed or unverified. Map to exact workflow nodes, files, calculations, queue boundaries or destination records where accessible. Verify platform capabilities from primary documentation when relevant. Otherwise name the boundary and how to verify it. Include a field only if it could change a judgment, diagnosis, action or test.

| Branch / decision ID and question | Event, trigger and precise capture point | Recorder and evidence source | Fields with types, units, allowed values and missing meaning | Join keys and time semantics | Finding, owner view and response | Coverage check and test ID |
|---|---|---|---|---|---|---|

**Place evidence where it can still be observed.** Apply the relevant rows below. Keep the human meaning stable when the tool changes.

| Boundary | Distinctions to preserve |
|---|---|
| Obligation and input | Independent trigger, expected owner, due time, goal and baseline. Record query or selection, source version, coverage, exclusions, freshness and fallback. Distinguish absent, inaccessible, filtered, stale, empty and zero. |
| Interpretation and decision | For calculations pin definition, numerator, denominator, unit, window, comparator, transformations and uncertainty. Link decision-time inputs, options, applied rule and version, choice including deliberate inaction, concise stated basis, uncertainty, expected effect and next check. Receipt of information alone leaves its use unproven. |
| Delegation and waiting | Link dispatch, receipt, fields sent and bound, claim, lease, refusal, expiry, completion and parent use. Check silence independently. Account for competing owners, restarts, late replies and human takeover. |
| Effect and retry | At the last reversible point on every attempt record which checks ran, approval scope and expiry, current eligibility and proposed change. Separate request, transport, business response and independently observed destination change. Reconcile timeouts, partial success, duplicates and reversals before attributing an effect. |
| Follow-up | Link the matured outcome, comparison group, revisions, outside influences, harm and response to new evidence. Avoid double credit across workers. Report association separately from incremental impact. |

**Make the joins implementable.** Define a repeated decision type separately from each occurrence. Use stable work and object keys across runs, one logical action key across retries, distinct attempt, event and destination identifiers. State which source issues each key, link direction and expected counts on both sides. Preserve many-to-many links, corrections and unmatched records. Never invent provider IDs or infer a causal link from clocks alone.

Define a common record with workspace and environment, source, actor, operation, schema and workflow revisions, event time, observation time and evidence reference. Add first availability, actual input version seen, parent or linked runs, model, tool and receipt references as needed. Use explicit offsets, deadlines and late-data rules. Use bounded tags with meanings and allowed values. Keep unique identifiers and free text out of tags. Separate complete counts from sampled detail. Avoid counting overlapping time or cost twice.

**Minimize exposure.** Allowlist fields and mask before export. Inspect default capture of prompts, tool arguments, outputs, errors, metadata and attachments. Exclude secrets, raw sensitive content and cross-workspace material. Set access, retention, expiry and a synthetic leak check. Prefer opaque references or safe proxies. Keep owner summaries separate from restricted evidence. For any extra exploratory observation state the unanswered question, cost, privacy boundary and drop condition. Keep it out of scoring until validated.

**Demonstrate one complete trace.** Give one row or structured record per event, even in a concise handoff. Declare shared constants once. Check every required field, type, event name and reference against the example. Mark unavailable values explicitly. Give a reproducible query or precise matching steps from the owner's question to the records and back. Remove a decisive record and show what becomes uncertain. Resolve any join the example needs but the design omits.

For example, this synthetic excerpt tests “sent by noon.” Workspace `demo`, test environment, workflow v3, schema 1, work `W7`, 10 June 2026 UTC. All IDs are opaque strings. Recorder is also actor. Observation equals event time here.

| Event ID | Time | Recorder | Event | Evidence ref | Detail |
|---|---|---|---|---|---|
| E1 | 11:45 | Intake | referral.due | R1 | Due 12:00 |
| E2 | 11:59 | Outbox | referral.sent | R2 | Message M4 |
| E3 | 12:01 | Desk | referral.received | R3 | Message M4 |

Start with E1. Match sends by work and workspace within the environment, then receipts by message. Dispatch met the deadline. Receipt came later. Remove E3 and receipt becomes unknown while the send verdict stands. This excerpt illustrates one boundary. Use the target workflow for the complete example.

## 6. Verify and improve

Walk the full ordinary journey and at least the three highest-risk failures where available. Rank by harm, detectability and recovery. Account for every remaining material branch. Include human rescues, disagreement, tool errors hidden by successful requests, stale approvals, races and late evidence when relevant.

- For each critical decision link a valid choice, acceptable alternative or justified abstention, harmful shortcut and similar case where one fact changes the answer. Include a case where two plausible definitions give different verdicts. Reuse cases across decisions. Give starting facts, trigger, allowed and prohibited actions, deadline, expected observations, independent assertion and failure signature.
- Use records or paper for design. For authorized setup also run the synthetic checks in the activation guide through the relevant code path. Reveal facts in availability order. Hide the decisive evidence and require uncertainty where warranted. Change the route while preserving the constraints and protect valid alternatives. Separate proposed tests, desk walkthroughs, historical observations and verified live signals.
- Assess decision quality with evidence available then, rule adherence, execution and confirmed effect, business outcome, and response to new information separately. A lucky result can conceal a broken process. An agent can follow a harmful rule. Keep pending outcomes unscored. Separate deterministic assertions from judgment calls. For automated judgments compare against human examples and measure false alarms and misses.
- Define who reviews what and when. Keep exceptions, corrections and disagreements separate from a representative random sample. Show counts, pending items and unknowns. Record the owner's judgment, reason, date, evidence, scope and dissent. Classify whether the goal, rule, data, choice, execution or observation needs attention. A single exception stays local.
- Turn confirmed lessons into versioned tests with a contrasting case. Reserve untouched examples. Compare baseline and candidate on the same cases, including prior successes, repeat variable runs, and propose the smallest change at the responsible layer. Set a measure, harm check, review window and reversal condition. Verify comparable real outcomes before claiming improvement. Retire unused fields. Keep recurring unmet needs separate from confirmed defects, with a counterexample and a cheap test.

## 7. Deliver the result and transfer the next step

Lead with a plain-language finding, an example, the limit of the evidence and the next useful action. Show only what the owner needs to decide. Put the detail behind it in linked sections or files.

1. **Workflow map and research.** Give scope, versions, sources, grouping decisions, owners, state changes, exceptions and blind spots.
2. **Decision register.** For each stable ID give recipient, next action, work saved, prerequisites, behavior codes, trigger, intended change, existing rule, evidence threshold, acceptable choices, prohibited effects, unresolved assumptions, success and harm measures, timing and preferred display. Preserve confirmed answers and competing views. Include the quality record once and link it by revision from traces, evaluation results and improvement decisions.
3. **Trace specification.** Supply the populated capture rows, event and field definitions, links, privacy and sampling settings, reconciliation procedure and worked trace.
4. **Verification and review.** Link each case to its evidence, expected verdict, review procedure and regression test. Report exactly what was checked.
5. **Ready-to-use handoff.** Address the implementer directly. Name the workflow, revision, package references, authorized limits, freedoms to preserve and open access questions. Order changes by dependency and risk. For each location give the existing signal to reuse, gap, proposed change, acceptance check and rollback. Require isolated tests, confirmation of arrival against independent counts, links, timing, deduplication and privacy, plus a first owner review set. Keep behavior changes, permissions and deployment subject to separate authorization.
6. **Delivery and eval status.** Include the target, changes, independent evidence of arrival, negative controls, repairs, unverified paths, rollback and the eval owner's first runnable test or the verified experiment receipt, plus the next benefit to examine. Use separate status lines for installation, local proof, target delivery and eval readiness. Say which stage the receiver owns. An interview ends at the next unresolved judgment.

Reconcile branch → decision or obligation → evidence or gap → test → owner response in both directions. Report design coverage and observed coverage separately with units, denominators and unknown scope. Do not count uninspected areas as covered. Each external effect needs an independent confirmation route or explicit unknown. Every proposed improvement needs an outcome and a regression check. If warranted, limit authority recommendations to the affected decision, evidence, uncertainty and review condition. For an authorized transfer, verify the intended receiver and record delivery. Otherwise leave the package ready to use. Close each eligible ticket with the evidence for its own scope. Reopen affected tickets if the term, spec, destination or proof changes. Update the ontology, plan and tracker before continuing.
