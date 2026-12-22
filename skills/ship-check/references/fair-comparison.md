# Ways a comparison can mislead

Check these before running, and again when a result surprises you.

| Problem | How to notice | What to do |
| --- | --- | --- |
| **More than the change differs** | Different model version, tool, data snapshot, date or prompt around it | Record both setups. Run again with one difference. |
| **The agent saw the answers** | The expected answer, grading notes or a later fact is in its input | Search the real request that was sent, including metadata. Discard those runs. |
| **Runs affect each other** | The second run finds files, messages or memory left by the first | Reset state before each run. Run the versions in mixed order. |
| **The grader changed** | A new grader prompt, model or cut-off between versions | Grade the saved outputs of **both** versions with the same grader. |
| **The grader rewards a shortcut** | Longer, more confident or more cautious answers win | Add a case where the shortcut is wrong, and one where a plain answer is right. |
| **The version could edit its own test** | It has write access to cases, graders or results | Move them out of reach and run again. Treat an attempt to change them as a failure, even if scores match. |
| **Failures went missing** | Fewer rows than cases × runs × checks | Find the lost runs. A crash or timeout is unknown until someone knows what happened. |
| **The approved parts changed too** | A request to edit one section rewrote others | Protect the untouched parts with their own check. |

## When the definition of good changes

If the owner changes what counts as a pass, the old and new numbers can't be compared. Grade the saved outputs of both versions again under the new definition, then `lock` with the reason.

## Keep fresh cases back

A version tuned on the same cases for weeks learns those cases. Before a big release, run both versions on cases nobody used while making the change.
