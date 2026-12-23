# Files for a trial

These sit beside `goal.toml` in the `quality/` folder. `quality.py check` reads them too, and names the row and fix for every problem.

| File | Who writes it |
| --- | --- |
| `trial.toml` | You and the owner |
| `business.csv` | An export from the business's own system |
| `groups.csv` | `plan-trial` for a random split, the owner for a matched one |
| `decisions/` | `quality.py`. It keeps the plan and both answers. |

## trial.toml

| Setting | Meaning |
| --- | --- |
| `version` | The version on trial, with the same name as in the ship check |
| `start`, `end` | First and last day, both included |
| `split` | `"random"`, `"matched"` or `"none"` |
| `units` | What one unit is called, in the plural. Used in messages. |
| `advice_used` | The share of advice people must follow for the trial to count, such as `0.5`. Leave it out when the agent acts by itself. |

One folder holds one trial at a time. Changing any of this, the measure, the watch list or the groups after planning stops the result until it's changed back. Before the start you can plan again.

## business.csv

```csv
date,unit,segment,spend,qualified_leads,advice,advice_used
2027-01-17,summer-sale,easy,1240.50,18,6,4
2027-01-17,new-region,hard,980,5,3,3
```

- **One row for each unit and date.** Daily or weekly both work. Date a weekly row with its **last** day, or it will look settled too early.
- **`segment`** is optional: easy and hard, large and small, new and returning. Each unit stays in one segment. Segments are compared separately, so a shift toward easy work can't pass as progress.
- **Then the columns** that `goal.toml` names in `top`, `bottom` and each watch `column`. Plain numbers, 0 or more, with no currency signs. Refunds go in their own column.
- **`advice` and `advice_used`** count what the agent suggested and what people did with it. Only needed with `advice_used` in `trial.toml`.
- **Empty means unknown, and 0 means none.** A unit that did nothing still needs a row with 0. If a group is missing many more rows in one period than in the other, there's no answer until they're filled in. Weekdays on which nobody ever has a row don't count.

Cover the trial and the same number of days before it. Planning works best with one more stretch of the same length before that, already settled.

## groups.csv

```csv
unit,group
summer-sale,agent
new-region,usual
```

`agent` gets the new version and `usual` carries on as before. Units that appear after the plan are left out and counted.

## Export without fooling yourself

1. Export the same columns, filters and time zone for both periods. A changed definition looks exactly like an effect.
2. Take the date the work happened, not the date the result arrived. The tool uses `settles_after_days` to wait for late results.
3. Match each result to its unit by a stable ID. Remove repeated records. If a result could belong to two units, leave it out of both and tell the owner how many there were.
4. No reply isn't a refusal. Leave it empty until it's known.
5. Compare the totals with the system's own report before you use them.
