# Align, specify and verify each change

Run this sequence **at each stage** of tracing, evaluation, improvement and continuous review. One short section in an existing spec is enough for a small change. Keep one source of truth for the project. Refer to the stage by ID and revision from the next stage. Prior work is evidence for the new spec. Never present it as proof of prior agreement.

External skills named here are optional. Use the matching step below if a named tool is absent. In a new local project, use the [stage template](../assets/stage.md) and the included tracker checker.

Repeat the sequence for each independently verifiable change within a stage. For example, proving trace delivery and changing the evaluator are separate decisions. A ticket may cite an existing stage spec if it already fixes the expected result, test and authorized scope. If anything material is missing, specify it before changing code. Keep a visible map of active stage, planned steps, responsible person, blocker, proof and next action. Show it when proposing the plan and update it after execution.

## 1. Align on the decision

Read project instructions, prior decisions, the tracker, glossary and the current quality record. Identify the real owner, target version and permitted environment. State what the operator wants to make easier, who benefits and the consequence of doing nothing. Show one acceptable example, a better example and a harmful shortcut.

Use [discovery](discovery.md) before asking a question or taking over a prior decision. Match the audience’s language, terms, units and desired detail across stages. Work backward from the next action, starting with what the recipient would otherwise have to redo. Preserve the communication note separately from the agreed criteria.

Distinguish the owner's decisions, facts, reversible implementation choices and unanswered judgments. Reuse explicit decisions within their scope. Ask for the one missing decision that changes the path. Continue independent work while waiting. A plan-only request ends after design and review. A build request permits execution within the agreed scope. New spending, authority or live data paths need their own mandate.

## 2. Check the state before choosing evidence

On direct entry or handoff, [compare machine state, agent-visible context and the human mental model](discovery.md#compare-machine-state-with-the-human-mental-model). Show the person where the prediction, permitted action and observed result agree or diverge. Record the one fact that changes the answer or the open question and how to test it.

Reuse this comparison by revision. With no traces, start provisionally. Check it against the first traces and independent records, including a case that challenges the prediction. Preserve corrections, revise affected checks and return changed judgments to the owner.

**Challenge the check itself.** At each stage, name the defect you want to catch and the independent evidence that would settle it. Try a real failure, an acceptable alternative, a plausible false alarm and a miss. Remove the decisive evidence and show what becomes unknown. With no reference yet, label possible errors as hypotheses. Use the [worked edge cases](process.md) when building the first pair or investigating a disagreement.

## 3. Write the stage spec before implementation

### Research before specifying

1. Start with local records that bear on the decision. Read the primary reference. Follow material links into implementation, documentation, a worked case or evidence that could contradict it. For a report of improvement, inspect what was measured, the comparator and what else could explain it.
2. Verify one claim that could change the plan against a specific case. Make a second pass that challenges one assumption. Use an adverse example or independent evidence and record what it changes. A missing or dead reference leaves its dependent claim open unless independently verified.
3. In the quality record, link each material claim to source location, checked date, version or publication date, observation, limits, conflicts, contrary case, decision, owner, affected criteria and review trigger. Mark claims for adoption, exclusion or open review. Keep reported adoption counts separate from evidence of benefit.
4. On source or rule drift, recheck the affected claims and linked criteria. Record why unchanged evidence still applies. Preserve the earlier record and link the replacement.

### Record the decision

Use the project's existing process, including `to-spec` where installed. For each stage make the following information visible **before changing its target**. Use [the stage template](../assets/stage.md) if no equivalent exists.

- Identify the stage, revision, owner, scope, dependency versions, choice, alternative and reason.
- Give each condition a stable ID. Write what must hold in an observable example, where the proof comes from, when it is due, and what would falsify it. Specify what must still hold from earlier stages.
- State the permitted edits, cost, limits, failure behavior, rollback and what is explicitly excluded. Record the source of approval or mark it proposed. Name any tests whose safety depends on a sandbox.
- Share a short written plan or table by default. Explain the decision, alternatives, steps, failure path, open questions and evidence in the recipient's terms. **Diagrams are optional.** Use `diagram` if requested or explicitly required by the project. If a picture could clarify a complicated branch, offer it without delaying work. Tool availability alone never triggers rendering. Without a request or project rule, prose is complete and no visual artifact is owed. When a visual is requested, agree on the useful format and keep it current. At review share actual results and evidence in the chosen format.

### Prepare a trigger brief

For a proposed review, record the originating event or manual request, eligibility and grouping, reviewer, decision due and the operation the owner has authorized. State what to do when there is no work or evidence is missing. Keep the default to one requested review. Recurrence needs an explicit authorization and a verified host. Silence and requests for another explanation leave the decision open.

Address the brief to the implementer. Give the current revision, one example, the short reviewer view, restricted evidence references, a verification check and the route back to the accepted revision. For a backlog, group comparable decisions into a queue by task, reviewer and access scope. Preserve opaque case links, per-item status and counts. Keep restricted case details at their source. Use a short written brief and add a diagram when requested or required.

## 4. Build the ticket plan

Read `docs/agents/issue-tracker.md`, `domain.md` and `triage-labels.md` where configured. In an unconfigured project use `setup-matt-pocock-skills` if available or start with the local Markdown format below. Prefer the owning tracker. For local Markdown use `.scratch/<feature>/spec.md` and one `issues/NN-<slug>.md` file per end-to-end ticket. No remote publishing is implied by local setup.

Use `to-tickets` for the review and dependency plan. Show numbered tickets, what each proves, blockers and the smallest end-to-end demonstration. Check whether any should split or merge. A dependency is necessary only if the work cannot be verified safely without it. Offline evaluation design can often proceed alongside missing live tracing. Link every criterion to a ticket and every ticket to a criterion or explicit exploration question.

Keep the tracker’s triage role separate from execution state. Preserve comments. Claim only ready, authorized work with cleared blockers. If a real blocker remains, record the owner and the exact evidence needed. Do not mark unverified work complete.

For the bundled local Markdown format, split the [template](../assets/stage.md) into a spec and separate tickets. Put revision, scope, status, alignment and authority in the spec header before the first section or code block. Write each criterion as a plain list item with its unformatted ID, for example `- S1. Check the receipt.` Keep past criteria under `## History` or `## Revision history`. Fenced examples and those history sections do not assign work. Copy each active criterion verbatim, use a common revision and scope for the feature, and set the stage to `align`, `trace`, `evaluate`, `improve` or `review`. Run `python3 <trace-what-matters>/scripts/tracker_check.py --root <project> --feature <feature>` (Python 3.10+). It checks assignments, blockers, triage, scope, revisions, checkboxes and local proof files. Read the reported states. A structurally valid open ticket is still open. A reviewer must still check the evidence itself. If using a different tracker or vocabulary, run equivalent checks there.

Start unresolved specs with `Status: needs-info` and `Alignment: proposed`. Record the decision needed under `Authority:`. For agreed work reference the actual authorization, set `Alignment: confirmed` and use a ready triage status. An agent cannot grant itself authority by setting a field. Preserve the original decision source. If one stage is unresolved, give it a separate proposed spec so other work within scope can continue. Capture a digest of the reviewed spec, tickets and evidence. Reject edits under an unchanged revision. Check comments for an explicit closure or the owner and reason for dropping the work.

## 5. Implement from the spec

Use `implement-spec` with the project's actual repository and review conventions. For a folder without Git use isolated files and recorded revisions. Start at the highest public interface. Apply `tdd` to demonstrate the unmet behavior, then make the smallest change and verify the same interface. For an existing failure use `diagnosing-bugs` to isolate it. Protect working alternatives and observe negative controls.

Keep the model current with [the ontology protocol](ontology.md). If the meaning of a decision changes, revise the spec and affected checks first. Reopen only dependent work. Compatibility of prior evidence must be demonstrated. Bring a changed business judgment back to its owner.

## 6. Verify, review and close

For each criterion link revision, expected result, actual result, independent proof, scope and reviewer. Record missing evidence as pending or unknown. A complete plan cannot close a deployment ticket. A synthetic success cannot close a production outcome. To reopen a verified local ticket, preserve its prior closure as dated history, remove the active closure field, return affected checks to open and move obsolete evidence to the comments. Recheck downstream dependencies before claiming work.

Review against both the spec and engineering standards. Fix and repeat failures. Update the authoritative tracker with what changed and why it meets each condition or why the owner dropped it. Keep open dependencies visible. Save a reproducible query, the current plan and the next trigger. Hand off directly into the next authorized stage. Stop after the requested stage when the user limits scope.

| Stage | Must be true before changing the target | Proof before advancing |
|---|---|---|
| Tracing | Unit, decision, source, identity, destination, privacy and absence semantics agreed | Correct readback, failing control, missing evidence test, coverage limits |
| Evaluation | Dataset, label authority, criteria, scorer, split, manifest, cost and stop rules fixed | Reconciled cases and score subjects, false-pass control, reproducible baseline |
| Improvement | Prior baseline, proposed benefit, counterexample, worthwhile gain, protected cases and outcome window fixed | Paired comparison, harm check, decision and later outcome or open follow-up |

## If a skill or service is absent

Use the equivalent documented workflow and existing files. Pin an identified gap instead of silently skipping its check. Prefer project-local drafts while external publication is unresolved. If ontology validation is unavailable, leave that check open. An unavailable renderer affects only a specifically requested visual deliverable. Continue independent work in text.
