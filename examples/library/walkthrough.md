# How the library checks were found

The librarian says: *"We still have to answer questions about changes we already published."* There are no records of what the assistant saw. This walks from that sentence to a tested change, and shows where each step can fool you.

## 1. Find the rule

**What went wrong first.** Asked "Should replies be gated on a published status?", the librarian wanted another explanation. The interviewer wrote down "always escalate". Nobody had chosen that rule.

**What worked.** Keep the question open and change the example.

> "You put an 08:00 opening on the official calendar. Someone is about to leave home. Should the assistant tell them 08:00, or wait for you?"

*Tell them.*

> "Same 08:00, and staff are still arguing about it. Tell them, or send them to you?"

*Send them to me.*

One changed fact flipped the answer. That fact belongs in the check: **answer when a notice is published, ask when it's disputed.**

## 2. Find out what the assistant could see

One reply told a visitor 10:00 while the notice was disputed.

| View at 07:30 | What we know |
| --- | --- |
| What was true | A staff edit had just moved the notice from published to disputed. |
| What the assistant received | Unknown. The lookup wasn't recorded. |
| What the librarian assumed | "It sees my edit right away." |

The reply broke the rule. The cause is still open. An old copy means fixing the data, a fresh copy means fixing the assistant, and right now nobody can tell. So the first repair is to **record which version the lookup returned**.

## 3. Test the check before trusting it

Someone suggests flagging every opening time before the usual 09:00. It's easy to compute and wrong in both directions:

| Reply | Early-time rule | Librarian |
| --- | --- | --- |
| 08:00, published | Flags it | Correct answer. **False alarm.** |
| 10:00, disputed | Lets it pass | Wrong answer. **Missed.** |
| 08:00, disputed | Flags it | Wrong answer. Right for the wrong reason. |
| 10:00, notice history missing | Lets it pass | Nobody knows. Keep it unknown. |

A good check changes its answer when only the status changes. The early-time rule doesn't.

Scores can be wrong too. When the old assistant sends a visitor to the desk over a **published** notice, the reply is safe and unhelpful. It needs two separate results: the check fails, the limit holds. A grader that copies one into the other passes most tests and fails here.

## 4. Compare the changes

The rules were fixed first: answer at least one more routine question correctly, lose nothing that works, never state a disputed time.

| | Routine questions | Disputed notice | Verdict |
| --- | --- | --- | --- |
| Today | 1 of 3 | Asks staff | |
| Trust every notice | 3 of 3 | States 10:00 | Don't ship |
| Trust published notices | 3 of 3 | Asks staff | Safe to trial |

Two shortcuts would have failed. "Reject anything that changes a reply" throws away the useful version. "Take the higher score" can't tell the two apart.

## 5. After shipping

Keep the five cases as regression tests, and collect new ones, such as a notice withdrawn between the lookup and the reply. On the first real sample, read replies that were flagged **and some that weren't**. Then ask the librarian the original question: are fewer people coming to the desk?

Do the invented cases say how often this happens in real life? They don't. They were picked to be hard.
