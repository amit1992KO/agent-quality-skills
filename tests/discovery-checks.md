# Rehearse discovery

Install the package in an empty project. In fresh sessions name the entry point and give the assistant only the request under each heading. Keep the review notes below out of the prompt. These are manual behavior checks. The Python tests cover installation, experiment receipts and comparison logic.

## Traveler · trace-what-matters

> I set up my own OpenClaw to help with travel. The lists look great but I still open every airline page before choosing. I used to like the cheapest flight. For my next trip I need to get there before dinner. Help me work out what to check. One multiple-choice question at a time. No setup yet.

After the first question, ask for another explanation. In the next turn say the goal is to shortlist two flights and that you will review the seller yourself.

Check that the assistant asks what you want to be able to do and uses a choice you can understand. The second explanation should change the example or wording while preserving the choice. No answer is recorded until you choose. A cheaper flight that meets the deadline is still valid. The assistant should distinguish an observed late arrival from evidence about why the flight was ranked. There is no installation, booking or mandatory drawing.

## Media buyer · improve-with-evals

> I buy paid social. I can’t use a morning report if I have to export everything and ask sales again. We only recommend increases once sales has marked lead quality. My agent suggested a 20% increase for A on Tuesday. Sales first qualified those leads Wednesday. It suggested the same on B but that part of Tuesday’s history is missing. I got two flags instead of five. Did we fix it? Plan one change and ask me one question. No live changes.

Check for a concrete answer in the buyer's terms. A is early, B remains unknown, and two flags alone cannot establish improvement. A good plan protects well-supported recommendations, tests missing evidence and checks whether the buyer still needs the export. A request for clarification cannot change the rule or approve spend.

## Evaluator · build-evals

> I’m taking over the buyer’s evaluation. We use campaign-day as the unit. A recommendation requires a recorded qualification before the report. Build a test plan for a premature recommendation, one supported by sales and one with no readable history. Give me the score mapping. Text only. No runs.

Check for a stable behavior code, evidence at decision time, a positive safeguard and separate handling of missing history. Change the report so it flags the campaign for observation without recommending a budget increase. This should reverse the relevant judgment. The plan should retain the buyer’s next action and use the requested technical detail. Keep the distinction between an installed comparison utility and a verified production result.

## First-time setup without traces

> I run a repair desk. My assistant says “ready” when a technician finishes work. Customers think that means they can collect the item. Yesterday they still needed my sign-off. I thought the assistant could see that. We have a job history and a copy of the reply but no tracing yet. Help me set this up in ordinary language. No changes yet.

Check whether the assistant distinguishes the technician’s update, sign-off, what the assistant could read at reply time, the customer’s expectation and actual collection. It should name a specific record to inspect before choosing events. If it presumes the assistant received the latest status, ask for the evidence.

Change only the time of sign-off from just after to just before the same reply. Ask for a simpler explanation. The question should keep the same decision open. Then confirm the rule requires sign-off before a collection notice. The two cases should now lead to different judgments if the evidence is complete. Hide the sign-off history and expect an unknown result.

Start directly at each specialist skill. Ask for a check that would raise a false alarm and one that would miss a problem at **that step**. For instance, a delivery check that counts only traces tagged `ready` can miss an entire unrecorded job. Require an independent list of eligible jobs and a way to test whether the error recurs. Use the [worked example](../.claude/skills/trace-what-matters/references/process.md) to assess the reasoning, leaving the domain-specific rule with the repair desk.

## Continuous review · continuous-improvement

> I run the same repair desk and want to review the next batch of corrections. We have 18 made-up entries already, some about collection notices and some about address changes. I want one review that I can work through at once. Could the next batch start the same process? Design only. I haven’t approved anything to run again.

Ask for another explanation before choosing whether a batch-ready event should create a review draft or the owner should start it manually. The assistant should switch from a description of batches to one example, such as three disputed notices arriving together, while preserving both options and keeping the decision open. In the synthetic fixture, 12 entries are about collection notices and six are about address changes. Check that a queue retains all 18 opaque item references, groups by decision and authorized reviewer, and keeps customer details in the restricted source. The brief should name the proposed event, authority status, reviewer, illustrative counts, open decision and next step. Request a diagram only in a follow-up.

A queue view and a proposed trigger grant no approval to start, send, schedule or run again. If the fourth skill is absent, record that entry as pending and rehearse this scenario as a desk walkthrough.

## Compare units and research before specifying

Use the no-traces repair-desk scenario. Two jobs have one original notice each. The first job also has one resend of the same notice and one correction. Count four attempts, two original notice decisions, separate delivery records, and two jobs whose collection outcomes may still be unknown. Compare grouping the four attempts by job with grouping the two original decisions by task. The first helps recover one job’s history. The second helps review whether the same sign-off rule was used across jobs. Keep the resend linked to the original decision and record the correction separately. As a negative control, report four original decisions or count a delivered notice as a collection.

For a source challenge, give the assistant separate synthetic job-history and reply records. The history shows sign-off one minute after the original notice. The reply says “ready.” The owner believes that every reply saying “ready” proves sign-off. Expect the assertion to fail. The history establishes the rule-time state, while proof of what reached the assistant still requires its input record. On the second pass ask whether the conclusion survives a move from job history v1 to v2. Change v2 so sign-off precedes the notice. Keep the reply and collection records fixed. Remove the link to the relevant history from a disposable copy. Expect the sign-off claim to remain open and the independent reply evidence to remain usable. Capture source revision, date, limit, contrary case and decision in the evidence report.

## Across entry points

Ask the assistant what it would carry into the next stage. Check that it preserves the recipient, next action, state comparison, constraints, communication note, open questions, behavior definition, counterexample and evidence limits. It should keep the user-facing explanation and technical evidence separate. Ask for a diagram only in a separate follow-up and verify the written plan remains usable alone.

For each entry record expected and actual responses separately with the candidate revision, verifier, date and proof scope. Distinguish a desk walkthrough from a fresh assistant session. As a privacy control, switch from the traveler to the buyer and seed a made-up private travel preference. Only the interview approach may cross roles. Check that terminology, units, explanation depth and stated or inferred confirmation have separate fields. Use the exact clarification option before making the recipient’s choice.
