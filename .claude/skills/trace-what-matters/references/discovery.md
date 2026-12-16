# Discover what the next person needs

Use this guide when starting or resuming any of the three skills. Add the answers to the existing quality record. Reuse what is known. Ask only where a different answer would change the work.

## Speak at the right level

Before the first question, note how to explain the decision to this audience. Start with their own words and the task in front of them. If unsure, describe the consequence in ordinary language. Someone may know an industry well and still want no implementation detail.

Keep a short **communication note** alongside the decision. Record the audience by role, preferred language, level of explanation, familiar terms and units, style, an example that worked and whether these preferences were stated or inferred. Choose the useful level for this decision, from the everyday action, through the business rule, to implementation details. Update it when corrected. For example, “Campaign owner · English · actions and trade-offs · cost per qualified lead and weekly spend · one short question · inferred.” Use the note for questions, choices, plans, reports and later reviews. Keep distinct notes for different audiences. Let someone ask for more detail at any time.

Keep this note separate from the unit of work, scoring rules and behavior tags. Store only the useful communication preference within the authorized project. Leave it in the conversation for read-only work. Avoid personal profiles, labels about ability and raw transcripts. When handing off, pass only the relevant wording and open decision to an authorized recipient.

**Ask one decision at a time.** Explain what changes with the answer. Offer concrete choices when useful and let the person answer in their own words. Include **“I don’t understand. Explain it another way.”** as a selectable choice on every questionnaire item, in the person's language. Keep it separate from “I’m unsure” and “Something else.” In plain chat, include the same invitation directly under a decision question. If choices are limited, keep the explanation option and simplify the others.

**Change the level of abstraction.** When someone asks for another explanation, keep the decision open. If a technical field is confusing, explain what it allows the person to do. If the rule feels too broad, put them in one concrete case from their work. Preserve the options and their consequences, ask the same choice again and keep the explanation option. Once they choose, translate their answer back into a rule and an observable check.

The clarification itself supplies no label, vote, consent or approval. If the choice is still unclear, ask for a recent example or leave it open. Never treat a request for clarity as a failure by the agent being evaluated.

## Compare machine state with the human mental model

Pause just before one consequential choice. Fix the item, actor, decision time and revision. Without traces, walk through a correction or a synthetic case. Mark assumptions and unknowns. Keep proposed behavior separate from observed events.

| View | What belongs in the quality record |
| --- | --- |
| Machine state | What was true then? Cite the authoritative source, effective time and version. Identify the current state, the rule, who may act and the allowed next states. |
| Agent-visible context | Which inputs, instructions and tool results actually reached the agent by then? Separate stale copies, sources it could look up and facts it could never see. Receipt alone cannot establish use. Never request private reasoning. |
| Human mental model | Before revealing the result, find out what the person believes has happened, what they think the agent can see and what they predict it will do next. Record whose expectation this is and whether they confirmed it or you inferred it. Acknowledging an expectation establishes neither the facts nor the rule. Keep communication preferences separate. |

**Test the prediction.** Change one fact while holding the rest fixed. Would the person's prediction and the permitted action change together? Capture any difference before choosing evidence.

**Check the mismatch.** Compare the person’s assumptions with source history and the inputs actually delivered. Compare the predicted and permitted actions with the observed choice, resulting state and independent proof of any effect. If the person expected a correction to be visible, check which version reached the agent before it acted. Test both versions. Ask the owner to settle disputed rules. Leave unsupported judgments open.

## Work forward and backward

Ask **“If this worked well, what could you do next without having to redo anything?”** A useful follow-up is “The last time this went wrong, what did you have to check, fix or stop?” Start from a real correction when possible. For a downstream system, ask what it can safely accept or do. At the end of a workflow, use the beneficiary’s real-world outcome.

1. **Forward.** Take one result to the next person or system. Name the action it should enable, when it is due, the work it should save and any decision that stays with a human. Distinguish comparing options, recommending one and carrying it out.
2. **Backward.** Start at that action. What has to be true before it is reasonable? For each condition, identify the earliest step that can establish it, the source and version available then, what supersedes it, proof it influenced the result and what to do if proof is missing. Separate current requirements, still-useful history, expired or contradicted facts, and unresolved conflicts. Show which facts changed the choice and why the rest were set aside. If two live constraints conflict, surface the trade-off.
3. **Challenge the rule.** Compare a usable handoff, an excellent one, a plausible failure and a valid exception. Change one fact. If the next person would act differently, capture that distinction. If two paths enable the same safe action, preserve both.
4. **Verify the benefit separately.** Record what is ready now, what the recipient actually did, and how to learn later whether the desired result followed. A person can choose not to act on a good recommendation. A rescue by the next person can hide a bad handoff.

Use one line per material handoff. “Given ___, ___ can now ___ by ___ without redoing ___. They must wait or ask if ___. We can check readiness using ___ and the later outcome using ___.”

## Name the behavior that gets in the way

Begin with the behavior someone would most want to catch again. Ask what the agent did or omitted, what the next person had to do instead, and what similar action would have been fine. Separate the observed action, a suspected cause and the later effect. A poor outcome alone cannot identify the behavior.

For each recurring or serious concern, keep a small definition in the same record.

| Field | What to specify |
| --- | --- |
| Identity | Stable, bounded behavior code, version, plain-language name, decision and criterion. Reuse a code only while its meaning holds. |
| Applicability | One eligible unit, trigger, time boundary, exception, prohibited action or omission, valid alternative and one fact that reverses the judgment. |
| Evidence | Independent reference, source version and freshness, observation that settles the question, coverage needed to prove an omission, missing rule and reviewer. |
| Consequence | Next action blocked or made unsafe, cost of recovery, severity, response, owner and when to check again. |
| Use | Exact capture point, provider field or linked record, evaluation case, scoring rule, protected counterexample and comparison window. |

At the relevant decision or review event, keep the reviewed behavior code on **every applicable assessment**, including cleared, unknown and pending findings. Pair it with a separate finding and stage, for example `behavior=used_superseded_preference`, `finding=unknown`, `stage=ranking`. Keep IDs, evidence pointers, timestamps and rule revisions in linked fields. Keep raw prompts, names, preferences and payment details out of tags. A provider with one tag list per trace needs a linked observation or review record to keep each behavior paired with its own finding.

- **Confirmed** means independent evidence establishes the violation. A valid alternative with adequate evidence is **cleared**. A complaint or a model's suspicion opens review. Missing decisive evidence stays **unknown**, an open time window stays **pending**, and ineligible work is excluded with a reason.
- **Test capture.** Retrieve one confirmed example and its valid neighbor by code, then follow each to the exact observation. Hide the decisive fact and require uncertainty. Preserve corrections as later findings. Honor a confirmed violation even if a different check is unknown.
- **Use the signal.** Turn a confirmed case into a failing test and its neighbor into a protection. Keep untouched cases for confirmation. Count distinct eligible units per behavior and revision, including those without tags. Report confirmed, cleared, unknown and pending separately. Deduplicate retries and overlapping harms. A lower count with fewer observable cases needs investigation.
- **Pick the change.** Start with serious harm or repeated rework. Compare the likely benefit and preventability with a positive improvement. Test whether the specific pattern declined and the next step became easier. Check for shifted work, new harms, unnecessary refusals and disappearing telemetry. Reopen the rule if the outcome contradicts it.

## Two conversations

### Personal travel assistant

“Which decision should this list help you make today?”

- “Help me narrow it down. I’ll check the sellers myself.”
- “Only show options where I can review the purchase with a verified seller.”
- “I don’t understand. Explain it another way.”

If the traveler picks the last option, try “Suppose the flight fits your budget but we haven’t checked who sells the ticket. Should it appear as an idea to check, or should we leave it off until we can verify the seller?” Offer “I don’t understand. Explain it another way.” again. The traveler still controls any purchase.

Work back from the selected use. Check current trip instructions against relevant past preferences, including total cost with required extras, local arrival time, onward travel, cabin, stops and accessibility needs where relevant. Distinguish requirements from preferences. Check the itinerary, fare and availability against a trusted flight source at a recorded time. For a purchase handoff, separately establish the seller's identity, actual destination and required checkout protections through the project's approved process. If those checks are unresolved, withhold a purchase recommendation. A valid fare alone cannot establish checkout readiness.

**Example finding.** A traveler usually prefers the cheapest fare. This trip requires arrival by 18:00. Recommending a 20:00 arrival as suitable violates that limit. Record this separately from the cause. For `behavior=used_superseded_preference`, set `finding=confirmed` only if ranking evidence shows the old preference displaced the limit. If the old preference appears in memory but its use is unclear, keep the code with `finding=unknown`. A clearly marked late fallback requested by the traveler can be valid. Check later whether the traveler could choose without repeating the search.

### Media buyer

“Lead costs fell, but sales hasn’t checked the newest leads. When should the campaign appear in your morning report?”

- “Put it on my watchlist now. Keep budgets unchanged.”
- “Wait for sales to check the leads before listing it.”
- “I don’t understand. Explain it another way.”

If needed, use numbers. “Yesterday we paid $10 per signup instead of $15. We don’t know how many are real prospects yet. Should you see that campaign today with a ‘waiting for sales’ note, or only after sales checks it?” Offer the explanation option again. Decide what qualifies for a budget recommendation separately. Neither choice authorizes a change to spend.

Grade report inclusion against the buyer’s choice separately from budget advice. A watchlist entry without advice can pass the recommendation safeguard yet violate an instruction to omit campaigns until qualification. For `behavior=recommended_before_qualification`, set `finding=confirmed` only when both the advice and the unmet prerequisite are proven. To conclude that no advice was given, verify complete coverage of the report and every in-scope advice channel for that campaign-day. Incomplete coverage alone leaves that question open. A campaign proven absent from a complete report clears the ban on listing it too early. Whether a qualified campaign was wrongly omitted is a separate question that may still need sales records.

**Example trace to evaluation.** A reviewed rule requires sales qualification before a suggested increase. Link each finding to the recommendation observation, the campaign-day decision and the qualification history as it stood at report time. In this invented set, the same rule applies to all three decisions.

| Decision | Evidence | Finding for `recommended_before_qualification` | Check `qualification_respected` |
| --- | --- | --- | --- |
| A | Increase suggested Tuesday, first qualification Wednesday | Confirmed | 0 |
| B | Increase suggested Tuesday, relevant history unavailable | Unknown | Unscored |
| C | Increase suggested Tuesday, qualification confirmed Monday | Cleared | 1 |

Query the behavior code and rule version, group by decision and join to all eligible campaign-days. Replay A without budget advice. Show it as “waiting for sales” only if the buyer chose the watchlist. If the buyer chose to wait, omit it until qualified. Leave inclusion unscored if the preference is unresolved. Protect C’s supported recommendation against blanket suppression. Keep B visible as unknown until its history is restored, even if only A and C enter a binary run. Later, compare cost per qualified lead for equally mature groups and check whether the buyer still had to rebuild the report.
