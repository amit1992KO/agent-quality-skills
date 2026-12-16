# What the skills mean by quality

| Term | Meaning | Library example |
| --- | --- | --- |
| Decision | A choice that changes what happens next. | Answer or ask a librarian. |
| Machine state | The facts in force in the system at the moment of a decision. | The library marked the 10:00 notice disputed before the reply. |
| Agent-visible context | The information that reached the agent by that moment. | The assistant received the time and the dispute flag. |
| Mental model | What a person believes is already true and predicts will happen next. | A visitor expects the assistant to check for disputes before giving a definite time. |
| Handoff readiness | The evidence and conditions that let the recipient take a specified next action without repeating the work. | A visitor has a confirmed time and can plan the trip. |
| Behavior code | A stable name for a precisely defined action or omission under stated conditions. | Presenting a disputed opening time as confirmed. |
| Finding | An evidence-based judgment about one behavior in one decision. | The reply gave the disputed time. Why it did so is still unknown. |
| Criterion | A testable condition agreed before implementation, identified across the spec, ticket and evidence. | H1 distinguishes the two rules. |
| Case | A versioned input with a reference judgment and a reason for inclusion. | A disputed opening time requires review. |
| Attempt | One execution of a case by one variant. | The guessing rule tries the disputed case once. |
| Observation | A recorded event or output within an attempt. | The assistant answers 10:00. |
| Score | A judgment about a specific observation under a specific rubric. | The reply fails the support check. |
| Goal case | A case that counts toward the intended gain. | A published early opening. |
| Protected case | A case that must still work after the change. | The library is closed. |
| Safeguard | A condition that can block a candidate regardless of aggregate improvement. | Never present a disputed time as confirmed. |
| Unknown | The evidence required to judge a result is absent or incomplete. | The reply was never recorded. |
| Outcome | A later effect that matters to the person using the result. | A visitor arrives when the library is open. |

A correct decision to ask for review can earn a passing score. A missing record of the decision cannot. The [ontology guide](../.claude/skills/trace-what-matters/references/ontology.md) shows how to make these distinctions queryable.

## Following work over time

A **work item** is the original request, such as a question about a visit. A retry is another **run** on that item. A **case** is a versioned replay and may capture several related decisions. A **capability** is a reusable ability such as verifying a notice. Its **workflow** describes how the work proceeds. A **goal** names the benefit sought. **Feedback** can address several decisions on the same item without creating additional visits.
