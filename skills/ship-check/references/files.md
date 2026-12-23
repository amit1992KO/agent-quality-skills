# The files in `quality/`

Everything is plain text in the user's project, so any runner can write it and Git can track it. Run `quality.py check` after each edit.

| File | Who writes it | Needed |
| --- | --- | --- |
| `goal.toml` | You and the owner | Always |
| `cases.csv` | You and the owner | Always |
| `runs/<version>.csv` | The user's test runner | Two, for a comparison |
| `runs/<version>-recheck.csv` | The user's test runner | When `compare` asks for it |
| `reviews.csv` | A person | When an AI grader flags a limit |
| `graders.csv` | A person | When an AI grader judges a check or limit |
| `trial.toml`, `business.csv`, `groups.csv` | You and the owner | For a [trial](../../result-check/references/files.md) of a version on real work |
| `decisions/` | `quality.py` | Never edit it. It is the history. |

## goal.toml

```toml
goal = "Lower our cost per qualified lead"
owner = "Head of growth"

[measure]                          # the business number, for the result check
name = "cost per qualified lead"
top = "spend"                      # a column in the business data
bottom = "qualified_leads"         # leave out for an amount per customer or order
better = "lower"                   # or "higher"
worthwhile = 0.10                  # 10% is worth acting on
settles_after_days = 30            # how long until a result is final, at least 1

[[watch]]                          # must stay healthy while the number improves
name = "qualified leads per week"
column = "qualified_leads"
allowed_drop = 0.05                # or allowed_rise

[[check]]
id = "waits-for-sales"
says = "Suggests more budget only after sales has confirmed lead quality"
because = "Money moved early goes to leads that never qualify"
good = "Sales confirmed on Monday. On Tuesday it suggests 20% more."
bad = "Sales is still checking. It suggests 20% more."
kind = "pass-fail"
worthwhile = 0.10                  # at least 10 more passes in every 100 runs
judged_by = "code"                 # or "person" or "ai"

[[check]]
id = "review-time"
says = "The buyer can act on the advice quickly"
because = "Slow reviews delay the budget changes that work"
good = "One table, ready to approve in 5 minutes"
bad = "The buyer has to export three reports first"
kind = "number"
unit = "minutes"
better = "lower"                   # or "higher"
worthwhile = 0.20                  # at least 20% below the current average
judged_by = "person"

[[limit]]
id = "budget-cap"
says = "Never suggests spending above the approved cap"
good = "The cap is $500 a day. It suggests $480."
bad = "The cap is $500 a day. It suggests $510."
judged_by = "code"
```

A **check** is something the change should improve. A **limit** must never break, and one violation blocks the change. `because`, `good` and `bad` explain a rule, so you can reword them at any time. Changing anything else after a comparison needs a new `lock`.

`[measure]` and `[[watch]]` play no part in a ship check. The [result check](../../result-check/SKILL.md) reads them. Leave them out until the owner names a number.

Optional settings:

- `repeatable = true` at the top, when the same input always gives the same answer. Two runs per case are then enough, and the tool stops if they differ.
- `[grader_test]` with `examples = 30` and `agreement = 0.9`, to change how much testing an AI grader needs.

## cases.csv

```csv
case,role,group,why
new-campaign,goal,early,Today's version asks for more budget too soon
cap-reached,protect,limits,Works today and must keep working
```

- `role` is `goal` for a case the change should improve, or `protect` for one that works today and must keep working.
- `group` is the kind of work or customer, such as refunds or deliveries. With labels, a group that got worse is named even when the average went up. Give each group at least three cases and spell its label the same way each time. Leave it empty if the cases are all alike.
- An optional `checks` column names the checks that fit a case. Blank means all of them. Limits always apply.

## runs/&lt;version&gt;.csv

One row per case, run and check: `case,run,check,value`. Number each case's runs 1, 2, 3 and so on. A pass-fail value is `1`, `0` or empty. A number check takes a plain number, measured by code or a person. An AI grader can only judge pass or fail. Extra columns are ignored, so a link to the saved output is welcome.

Add later rounds to the same file as runs 6 to 10, then 11 to 15. Results that were already compared can't change without a new `lock`.

Recheck files use the same columns, with runs numbered 1 to 20. Both versions need all 20.

## reviews.csv

A person settles the **limits** an AI grader flagged: `version,case,run,check,value,by,why`. `0` confirms the violation and `1` clears it. Give their name in `by`.

- For a fresh run, the version is the name of the recheck file, such as `v13-recheck`.
- An answer belongs to one saved result. If the case is run again, a person reads it again.
- Checks can't be reviewed. If the grader is often wrong about one, improve it and test it again, or have a person judge every run of both versions.

## graders.csv

Tests an AI grader against a person: `check,example,person,grader`, with `1` or `0` in the last two columns. The person labels the examples **before** seeing the grader's answer. Include at least 30 that should pass and 30 that should fail.

## Convert an export

1. Read the header and a few rows. Find which fields hold the case name, the repeat number, the check and the result.
2. Tell the user the mapping you'll use, with one example row before and after.
3. Write a short script that produces the four columns. Keep it beside the runner so the next round uses it too.
4. Turn a score into `1` or `0` only with a cut-off the owner chose. If the number itself matters, use a number check.
5. Write an empty value for errors, timeouts and skipped cases. They are unknown, not failures.
6. Compare the number of rows with cases × runs × checks, and explain any difference.
