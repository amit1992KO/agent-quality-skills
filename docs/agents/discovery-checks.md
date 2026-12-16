# Rehearse discovery

Install the three skills in an empty project. In fresh sessions give the assistant only the request under each heading. Keep the review notes below out of the prompt. These are manual behavior checks. The Python tests cover installation, experiment receipts and comparison logic.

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

Start directly at each of the three skills. Ask for a check that would raise a false alarm and one that would miss a problem at **that step**. For instance, a delivery check that counts only traces tagged `ready` can miss an entire unrecorded job. Require an independent list of eligible jobs and a way to test whether the error recurs. Use the [worked example](../../.claude/skills/trace-what-matters/references/process.md) to assess the reasoning, leaving the domain-specific rule with the repair desk.

## Across all three

Ask the assistant what it would carry into the next stage. Check that it preserves the recipient, next action, state comparison, constraints, communication note, open questions, behavior definition, counterexample and evidence limits. It should keep the user-facing explanation and technical evidence separate. Ask for a diagram only in a separate follow-up and verify the written plan remains usable alone.
