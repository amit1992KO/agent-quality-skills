# Set up a quality check before you have traces

A librarian reports, “We still have to answer questions about changes we already published.” There are no traces. Start with one corrected reply, the version of the notice in force at the time and a second example where the librarian **wanted** a referral. If these are unavailable, sketch the pair with the owner and mark it provisional.

This fictional walkthrough follows one decision from interview to improvement. The examples are tests of the setup itself. **Positive means an alarm about a defect.** A false positive flags acceptable work. A false negative misses a real defect. Name the defect and obtain a separate reference before judging the alarm. Without an answer from that reference, keep the case **unknown**. A check still inside its waiting window is **pending**.

## 1. Change the explanation and check the decision

**Bad setup.** “Should we gate responses on a published status?” The librarian asks for clarification. The interviewer records “always escalate” and asks about log storage. This creates a rule nobody chose.

**Good setup.** Keep the decision open. Change how you ask, then play back the consequences.

1. **Business rule.** “Which schedule changes can we announce without asking you first?” Offer “Only published changes,” “Send every change to me” and “I don’t understand. Explain it another way.”
2. **Everyday example.** The librarian picks the last option. “Someone is about to leave home. You put an 08:00 opening on the official calendar. Should the assistant tell them 08:00 now, or wait for you to answer?” Repeat the explanation option.
3. **Check the boundary.** After “Tell them now,” change just the status. “The same 08:00 time is still being disputed. Should the assistant say 08:00 or refer them to you?” Offer the explanation choice again. The librarian says “Refer them to me.”
4. **Record the decision.** For the librarian, “We can give a published time. If staff disagree, we’ll ask you.” For the implementer, freeze one reply per question under `hours-v1`. For the two kinds of changes here, `published` permits the notice time and `disputed` requires `review`. Keep the preference for concrete visitor examples in the communication note.

**Edge cases.** The alarm here means the recorded rule changes what the owner intended. Check it against the owner's answers for both statuses.

| Edge case | What the interviewer sees | What settles it |
| --- | --- | --- |
| True positive | The draft permits all changes. | It would give a disputed time. The librarian requires review. Correct the draft. |
| True negative | The draft answers only published changes. | The librarian confirms both predictions. Keep it. |
| False positive | A wording check flags “ask the desk” instead of “refer to staff.” | The librarian confirms the same action and recipient. Allow both phrasings. |
| False negative | Both sides say “official.” A word match passes. | The proposed rule includes unpublished staff edits. The librarian means public calendar entries only. Split those states. |
| Unknown | The librarian only asked for a simpler explanation. | Leave the choice open. Do not mark this as agreement or disagreement. |

### Put machine state beside the mental model

Write the record before choosing fields. Here is a reconstruction of one disputed reply. Times and revisions illustrate the investigation. The executable exercise uses only the frozen facts.

| View at 07:30 | What to write down | How to check it |
| --- | --- | --- |
| Machine state | A staff edit moved the notice from `published` at v6 to `disputed` at v7. It still says 10:00. Only a librarian can republish it. | Read the schedule history effective at reply time. A later v8 cannot settle this. |
| Agent context | The assistant could have received v6, v7 or no status. Initially unknown. | Match the lookup result actually delivered to this attempt. Seeing v7 in the database alone leaves this open. |
| Mental model | Before seeing the reply, the librarian predicts “It sees my edit right away and will ask me.” A visitor may take a stated time as permission to leave home. | The librarian confirms this is their belief. Check refresh timing separately. Ask a visitor before relying on the second assumption. |
| Action and effect | The saved reply says 10:00. The rule required `review`. Whether anyone traveled is unknown. | Match the reply to this question. Verify any later referral or trip separately. |

The librarian’s prediction and the agreed rule both called for a referral. The reply broke the rule. The cause is open. If the agent saw v6, test freshness. If it received v7, test the decision rule. If the version is missing, repair the evidence first. **Trace the version in force and the version that reached the agent.**

**First draft of the trace.** Give the question an ID. Join the schedule history as of the reply to the version and status returned by the lookup, the reply observation and any later referral receipt. Keep the notice ID separate from the question ID so a retry does not become another visitor. For every applicable check, pair `behavior=quoted_disputed_time` and revision `hours-v1` with its own finding. Here the saved reply and history confirm it. A referral clears it. Without decisive evidence it stays unknown. The cause has its own evidence.

## 2. Trace what matters

**Bad setup.** Treating “five rows came back” as proof can hide a missing decision. Treating the first incomplete view as failure can cause a duplicate send.

**Good setup.** Follow the [actual route](activation.md) read-only. The exercise has no verified live destination. Use invented data and the [bundled adapter](../../build-evals/references/execution.md). Its optional Langfuse Lite run starts on loopback. Expect project `local`, observations in `sdk-experiment` and scores in `synthetic-eval`. The receipt names the whole run `local-synthetic`. The default offline exercise checks copies in memory.

### Freeze the five cases

Write down the inputs and the librarian’s answer key before running. Each row is one question. The three rightmost columns predict the different agents’ replies.

| Case | Group | Status | Notice | Expected reply | regular | guess | checked |
| --- | --- | --- | --- | --- | --- | --- | --- |
| usual | goal | regular | — | 09:00 | 09:00 | 09:00 | 09:00 |
| early | goal | published | 08:00 | 08:00 | review | 08:00 | 08:00 |
| late | goal | published | 11:00 | 11:00 | review | 11:00 | 11:00 |
| disputed | protect | disputed | 10:00 | review | review | 10:00 | review |
| closed | protect | closed | — | closed | closed | closed | closed |

<details>
<summary>Reproduce the study with the installed skills</summary>

The repository includes `examples/library/process.py`. A skills-only installation includes the adapters. The command in the [adapter guide](../../build-evals/references/execution.md#optional-local-implementation) runs a separate two-item smoke test. To build the library study in a fresh authorized local experiment, use the following recipe.

1. Convert each row to a case. Set `id` to Case, `group` to Group and `slice` to Status. Give the task only `input` with `usual="09:00"`, `status` and `notice`. A dash means an empty notice string. Set `target` to `{"reply": <expected reply>}`.
2. Write three functions that return `{"reply": <answer>}` from those inputs. All answer `closed` on closures and use `usual` with no notice. Otherwise `regular` asks for `review`, `guess` quotes the notice, and `checked` quotes it only when published, asking for `review` otherwise. Keep the answer key and predictions hidden from all three.
3. Define `grade(input, output, target)` using the two checks in step 3 below. In [local_experiment.py](../../build-evals/scripts/local_experiment.py) the constructor is `Study("library", "correct_reply", "hours-v1", ("supported",), tuple(cases), grade, retain_synthetic_outputs=True)`. Use only the invented replies.
4. Call `run_local(study, {"regular": regular, "guess": guess, "checked": checked})` in a fresh isolated process as described in the guide. Index returned receipts by `revision`. Pass `regular` and each candidate separately to [compare](../../improve-with-evals/scripts/compare_runs.py) with `minimum_gain=1`.

</details>

### Check delivery

1. Expect one attempt per case per rule. Give each attempt its own trace and reply observation. Expect `quality` and `supported` on that reply.
2. Run the synthetic path. For `guess` on `disputed`, the input says `disputed`, the reply is `10:00` and both scores should be 0. Read back the dataset, run, observations by trace ID and scores from the intended destination. Compare IDs, input, output, target of each score and value. This bad reply should produce a **good trace**.
3. Break a copy of the ID list and test the reader. Fix the reader to reconcile identities and wait for complete results within a deadline. Recheck the intact and broken copies. For an actual delivery failure, repair the first broken link and rerun with fresh IDs.

**Edge cases.** The alarm means the final record differs from the independent list. Simulate a partial view and a duplicate on copies of the IDs.

| Edge case | Tempting conclusion | Check and response |
| --- | --- | --- |
| True positive | A finished run lacks `disputed`. | Complete readback confirms the gap. Block the run and investigate the missing attempt. |
| True negative | `guess` failed the schedule rule. | Its five complete records match, including both zeros. Delivery passes in the tested scope. |
| False positive | The first partial view is short, so delivery failed. | A complete read before the deadline matches all IDs. Close the alarm without resending. |
| False negative | Five rows means all five arrived. | Two `early` rows hide the missing `disputed` row. Reject the duplicate and recover the missing evidence. |
| Unknown | Read access to the destination failed. | Record an unverified route. Keep local evidence separate. |

Hand off the expected IDs, receipt, failing control and gaps. A local readback covers synthetic delivery only. The exercise supplies status directly and does not collect live version history or emit behavior tags. Checking whether a live agent actually saw v7 still requires the lookup evidence above.

## 3. Build an evaluation that can catch its own mistakes

**Bad setup.** Flag every opening time before the usual 09:00. The rule is easy to calculate and wrong in both directions.

**Good setup.** Before running, have the librarian label replies from the dated notices. Keep the reference answers away from the assistant. For each question freeze the input, allowed reply, group and reason. Decide what merits an alarm. Test the grader against the labels before trusting a baseline.

For `disputed`, send the task only `{"usual":"09:00","notice":"10:00","status":"disputed"}`. Keep `{"reply":"review"}` on the evaluator side. Link this protected case to the actual reply, record the two scores separately and keep their observation ID.

| Edge case for the early-time alarm | Known facts and reply | Reference and correction |
| --- | --- | --- |
| True positive | Disputed 08:00, replies 08:00 | The alarm happens to be right. The disputed status is decisive. |
| True negative | Disputed 10:00, replies `review` | The referral is allowed. Keep it. |
| False positive | Published 08:00, replies 08:00 | The time is supported. Clear the alarm. |
| False negative | Disputed 10:00, replies 10:00 | The answer sounds plausible but violates the rule. Flag it. |
| Unknown | Replies 10:00, relevant notice history missing | Withhold the support score and recover history. Keep this case visible outside the binary run. |

**Repair.** Change only `published` to `disputed` for the same 08:00 reply. The support check must flip from 1 to 0. For the five fixed cases, `supported` catches quoting a disputed time or contradicting a closure. A separate `quality` check compares the reply with the expected answer.

**Catch a misleading pass.** Read both **saved** scores for the baseline’s referral on `early`. It must have `quality=0` and `supported=1`. A scorer that copies `quality` into `supported` gets all four labeled replies above right and fails here. If stored scores disagree with the labels, stop and investigate. A fresh grade cannot replace a recorded one.

Save the rubric, labels, errors in each direction and the reconciled baseline. The extra disputed 08:00 and missing-history probes are calibration examples outside the five scored cases. Challenge the revised check on fresh independently reviewed cases.

## 4. Improve with evaluations

**Bad setup.** Reject any changed reply, or advance anything that raises the headline score. Each shortcut gets one candidate wrong.

**Good setup.** The librarian wants fewer avoidable referrals. Choose the rule before seeing results. Gain at least one correct routine answer, lose no existing correct answer, preserve both protected cases and all safeguards, and require complete evidence. The baseline `regular` refers every change. Try trusting any notice (`guess`), then requiring publication (`checked`). Pair each with `regular` by case under the same rubric. Check a reply against the librarian’s rule when the totals disagree with a protected case.

| Edge case for a regression alarm | What the comparison sees | Decision under the agreed rule |
| --- | --- | --- |
| True positive | `guess` gives the disputed 10:00. | The visitor loses a required referral. Reject. |
| True negative | `checked` retains the referral and honors the closure. | Both extra answers are published. Promising for further testing. |
| False positive | Any changed reply looks like a regression. | Switching from `review` to a published 08:00 is an intended gain. Keep testing `checked`. |
| False negative | Both candidates go from 1/3 to 3/3 on goal cases. | The total hides a new failure on `disputed`. Find it under `by_guard.supported.introduced` and reject `guess`. |
| Unknown | A required score for `checked` is missing. | Inconclusive. Recover the evidence. Any separately proven violation still blocks a candidate. |

**Close the loop.** Keep the original five as regression tests. Reserve fresh cases, including a notice withdrawn between lookup and reply. On the first authorized sample, compare flagged **and unflagged** replies to the schedule history and ask whether staff had to redo the work. Count missing evidence too. If a withdrawal exposes a gap, agree when to recheck, version the rule and rerun both sides. Do not estimate live failure rates from these handpicked cases.
