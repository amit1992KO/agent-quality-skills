# Words used in the skills

The same word means the same thing in every skill, file and message.

## From goal to result

| Word | Meaning | Library example |
| --- | --- | --- |
| Goal | What the business wants, moved by many things | Fewer visitors need a librarian |
| Measure | The business number that shows it | Desk questions per 100 visitors |
| Watch measure | A number that must stay healthy while the measure improves | Visitors who arrive at a closed door |
| Check | Something the agent does in one run that should help the goal | Gives the reply the librarian would give |
| Limit | Something that must never happen, however good the scores | Never states a disputed time |
| Case | One situation, with a reason for including it | The opening time is disputed |
| Goal case | A case the change should improve | An early opening was published |
| Protected case | A case that works today and must keep working | The library is closed |
| Group of cases | Cases about the same kind of work or customer, so a loss among them shows | Early openings and disputed times |
| Run | One attempt at one case by one version | The new version answers `disputed` once |
| Recheck | Fresh runs of a case that got worse, to rule out bad luck | 20 more runs of `disputed` |
| Lock | A saved copy of the rules, so later changes are visible | `decisions/001-plan.json` |
| Unknown | The evidence needed to judge is missing. It counts neither for nor against. | The reply was never recorded |
| Trial | Using the new version on part of the real work for a set time | Half the branches, for four weeks |
| Unit | What gets the new version or doesn't | One branch |
| Group in a trial | The units with the new version, or the ones without it | The six branches that try it |
| Segment | Units that are alike and are compared with each other | Large and small branches |
| Settled | Enough time has passed for a business result to be final | 30 days after the visit |

## Verdicts

| Verdict | Meaning | Name in version 0.1 |
| --- | --- | --- |
| Safe to trial | A real gain, nothing lost, every limit held | `promising` |
| Don't ship | A limit broke, or protected cases stopped working | `reject` |
| Your call | A real gain and a real loss, such as one group doing worse. The owner weighs them. | none |
| No worthwhile gain | It isn't better by the amount agreed as worthwhile | `insufficient_gain` |
| Can't tell yet | Something is missing. `Next` says what. | `inconclusive` |

## Answers about a result

| Did the number move? | Meaning |
| --- | --- |
| Moved | Clearly better, and by an amount that may be worthwhile |
| Didn't move enough | Any change is smaller than the worthwhile size |
| Got worse | Clearly worse |
| Can't tell yet | Too few results, or the answer isn't due |

| Was it the agent? | Meaning |
| --- | --- |
| Likely | Clearly different from a group picked at random that didn't have it |
| Possible | Clearly different from a group that a person picked |
| Unlikely | Little difference between the groups |
| Unknown | No other group, or people ignored the agent's advice |

**At a cost** is added when a watch measure went past its limit, whatever the main number did. **The agent not really tested** is added when people set its advice aside.

## What an agent knew

| Word | Meaning | Library example |
| --- | --- | --- |
| Decision | A choice that changes what happens next | Answer, or ask a librarian |
| What was true | Facts and rules in force at that moment | The notice was disputed |
| What the agent received | The part of it that reached the agent by then | A copy from before the dispute |
| What the person assumed | What they believed the agent could see and would do | "It sees my edit right away" |
| Delivery | Whether the record of a decision arrived. Separate from whether the decision was good. | A wrong reply, recorded in full |

**These are easy to mix up.** A retry is another run, never another visitor. A correct decision to ask for help passes a check, and a missing record of it doesn't. A passed check says the agent behaved as agreed, and says nothing about whether the measure moved.
