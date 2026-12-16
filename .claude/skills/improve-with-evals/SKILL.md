---
name: improve-with-evals
description: Choose where an agent should get better, learn from feedback and test a change against a baseline. Use for repeated improvement, quality plateaus, prioritizing capabilities beyond bug fixes, tracking gains over time, preventing regressions or deciding whether to keep, revise or roll back a change.
---

# Improve with evaluations

Help the owner answer **“What should become easier for someone, and what will convince us it did?”** Take one decision through a complete cycle. Keep the larger trajectory visible. A good cycle can end by rejecting a change or discovering the wrong thing was measured.

On direct entry or handoff, use [discovery](../trace-what-matters/references/discovery.md) to recover what the result must enable next and how to explain it. Use the recipient’s terms, units and level of detail. Offer **“I don’t understand. Explain it another way.”** on every decision question. Rephrase the same choice without counting feedback or changing authority.

For every run read the existing quality record, last decision, unresolved outcomes, active baseline and newest feedback. Use the project tracker and provider's run history. For a recurring or resumed run read [loop infrastructure](references/loop.md). Use the existing scheduler and engineering skills. Operate once by default.

Read the shared [stage workflow](../trace-what-matters/references/stage-work.md) and [ontology protocol](../trace-what-matters/references/ontology.md). External engineering and provider skills are optional. Follow the equivalent steps in these files and the provider's official documentation when those tools are absent. Reuse existing tracker and engineering skills. If unconfigured, use `setup-matt-pocock-skills` or the project's equivalent. Each cycle has a new or explicitly reused spec revision. Treat feedback as evidence for a proposed change. A plan-only request stops before implementation. A running timer never supplies missing authorization.

## 1. Define the direction before optimizing

**Check the state before choosing a change.** [Compare machine state, agent-visible context and the human mental model](../trace-what-matters/references/discovery.md#compare-machine-state-with-the-human-mental-model) even without a prior evaluation. Identify which mismatch the change should resolve and where it should leave behavior alone. Before trusting a gain or rejecting a change, try the [paired comparison edge cases](../trace-what-matters/references/process.md#4-improve-with-evaluations).

Recover the beneficiary, unit of work, constraints, acceptable alternatives, excellent example, proof and window from `trace-what-matters`. Find the measured baseline from `build-evals`. Reuse confirmed answers. If either is missing, fill the relevant gap and continue.

Start with a recurring costly intervention or a serious confirmed harm. Name who had to redo what, which next action stalled or became unsafe, and which earlier check could have prevented it. Work backward from the desired action to the smallest observable change. If there is no supported failure, look for a useful improvement among successful cases.

Study cases the owner accepted. Compare one that needed follow-up work with one the owner would reuse unchanged. Ask which extra judgment an expert made, who benefited and when doing it would be wasteful or unsafe. An owner might value a shorter review, better choices under uncertainty, less supervision, or fewer missed opportunities. Do not presume more actions are better.

Write the trajectory in the existing quality record.

| Horizon | Question |
|---|---|
| Protect now | Which permissions, outcomes, successful cases and cost limits must survive every change? |
| Improve next | What one newly useful behavior is within reach? On which eligible jobs, by how much, measured when? |
| Prove later | Which outcome should change for the beneficiary? Which counterexample would disprove the proxy? |
| Advance again | What evidence moves the capability into routine regression coverage? What harder or more valuable situation becomes worth addressing then? |

Give one concrete example of today's acceptable work and tomorrow's preferred work. Include the case where tomorrow's behavior should **not** happen. Mark new value judgments as proposals until confirmed.

## 2. Learn from feedback without chasing complaints

- Read corrections, approvals, reversals, reasons for edits, repeated manual work, costs, delayed effects, successful exceptions and exemplary results. Tie each to an opaque work ID, attempt, decision, evidence, event time and time it became visible. Preserve who judged it by role, scope, dissent and superseded decisions.
- Group findings by reviewed behavior code and definition version. Deduplicate by eligible decision, trace each to the exact observation and review a comparable success. Separate confirmed behavior, unknown coverage and suspected causes. Use prevalence, severity, avoidable rework and evidence strength to prioritize the next test.
- Keep a random sample of eligible work independent of complaints and ratings. Include silent, abandoned and untraced jobs. Report population, sampling probability where known, slices, missingness and maturity. A complaint discovers a hypothesis. Estimate frequency separately.
- Classify a signal as a changed goal, missing observation, faulty grader, ineffective behavior, tool constraint, different but valid preference, or unproven outcome. Check competing explanations. A single correction may be local. Never turn an unconfirmed preference into a global rule.
- For each credible signal state the existing rule, desired alternative, smallest distinguishing fact, counterexample, proposed owner and how to learn if it worked. Add an approved contrast pair through `build-evals`. Keep those discovery cases apart from untouched confirmation cases.

## 3. Choose one bet

Treat confirmed high-consequence harms as blockers to the affected capability. Otherwise compare at least one opportunity from already-good work with a defect or another opportunity. Rank by affected volume, value per job, likelihood the intervention can help, evidence strength, effort, downside and reversibility. Show ranges or unknowns. Explain what would reverse the ranking. A cheap distinguishing test can outrank a large speculative change.

Write a testable prediction **before changing the candidate**. Include baseline and population, change and mechanism, expected improvement, minimum worthwhile difference, protected slices, coverage, budgets, time window, downstream check, stop and rollback conditions. Give a candid reason for deferring the runner-up. When evidence is insufficient, improve the measurement or run a small discovery test first.

## 4. Specify, plan and run the experiment

Before changing a candidate, use `to-spec` to record the prediction, current and intended behavior, harm floor, test, outcome window, owner, authorization and rollback. Use `to-tickets` to identify blockers, evidence per criterion and the next review trigger. Map feedback, candidate, baseline, paired evidence and decision in the ontology. Explain what would make you reject, investigate, stage or reopen. Review changed trade-offs with the owner before crossing that boundary.

After alignment use `implement-spec` for ready tickets, one reversible change at a time. Respect the project's release path. The gain, guardrails and outcome proof are separate conditions.

Use the correct lever. For a data gap fix the recorder. For a bad judge repair and recalibrate it. For behavior, locate the first decision that could have changed the result. Consider context, examples, interface, execution, timing or policy. Use the project's normal diagnosis, implementation and review skills. Preserve all unrelated behavior. Create a reversible candidate within authorization, then run it. If access is limited, implement and label an isolated prototype.

Use `build-evals` for paired runs, with a fixed reference set, environment, scorer and equal budget. Reset each pair to the same machine state, clock and source versions. Match agent inputs unless changing access to context is the experiment. In that case record what each variant received. Randomize order and blind human comparison when relevant. Repeat variable runs, compare uncertainty at the work-item level, inspect segment losses and check cost and delay. Include a shortcut that can raise the average while hurting the user. Retain every attempt. Never change a rubric to rescue an experiment.

For compatible binary receipts use the optional [comparison tool](references/loop.md#compare-local-receipts). Prefer a native comparison that preserves the same checks. Report changed examples, wins, losses, unchanged, unknowns and remaining opportunities. Separate discovery from confirmation. Use [evidence guidance](references/evidence.md) for sampling, judge drift and mature outcomes.

For each targeted behavior report newly introduced, persistent and resolved failures plus missing evidence in each run. Inspect changes in eligibility or capture before claiming improvement. Check whether the recipient could proceed with less work, whether the work moved to another person and whether useful alternatives survived. A drop in tags alone proves none of these.

## 5. Decide and close the loop

| Result | Action |
|---|---|
| Harm, prior protected loss or breached limit | Reject or revert the candidate within scope. Keep the evidence and convert a confirmed failure into a regression. |
| Drift, missing evidence, conflicting labels or insufficient precision | Keep the previous baseline. Investigate the smallest uncertainty capable of changing the choice. |
| Valid comparison below the worthwhile gain | Stop that approach. Record the lesson and move to the next hypothesis. |
| Offline gains without harm | Mark promising. Confirm on fresh work and obtain any required approval for a bounded shadow or staged trial. |
| Gain holds in the intended population after the window | Record the decision and evidence. Promote only within authority, preserve the prior version for rollback and add the capability to protected coverage when stable. |

After an authorized release, revisit the **same eligible cohort** when outcomes mature. Account for drift, missing outcomes and side effects on other actors. Prefer randomized comparison where feasible. Mark observational results as such. Reopen a favorable decision if real outcomes worsen or the proxy fails. If a metric changes, bridge both versions on the same saved outputs or start a separate series.

Close each cycle in the project’s history with one decision, evidence links, change revision, unresolved risks, owner and the next trigger. Follow the outcome back to the original feedback. Record which signals were adopted, declined, disputed or still waiting and why. Return missing evidence to tracing, coverage gaps to evaluations and unresolved trade-offs to the owner. Never claim durable progress from one offline run. Close the experiment ticket with linked evidence even when its decision is to reject. Keep the downstream outcome ticket open until evidence matures. Reopen dependent work if the definition, scope or evidence changes. Update the plan and ontology to reflect what actually happened.
