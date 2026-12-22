# Example · Library opening hours

A library assistant sends too many visitors to the desk. Two changes make it answer more questions itself. Both reach the same score. One of them gives visitors a time the staff are still arguing about.

All data here is invented. Run everything from the repository root with Python 3.12.

## 1. Compare the two changes

```sh
python3.12 -I -B examples/library/demo.py
```

The rules were agreed first: [the goal](quality/goal.toml) with one check and one limit, and [five cases](quality/cases.csv). Three cases should improve. Two have to keep working.

Now ask the tool directly, from inside this folder.

```sh
cd examples/library
python3.12 ../../skills/ship-check/scripts/quality.py compare regular guess
python3.12 ../../skills/ship-check/scripts/quality.py compare regular checked
```

`guess` believes every notice. It answers all three routine questions and breaks the limit on the `disputed` case, so the verdict is **Don't ship**. `checked` believes only published notices and gets **Safe to trial**. Open [the saved results](quality/runs/) to see each value.

## 2. Try to break it

Work on a copy of the `quality` folder, then compare again:

1. Delete one row from `runs/checked.csv`. A missing result stays unknown and can't pass.
2. Change `disputed` from `protect` to `goal` in `cases.csv`. The tool notices that the rules changed after they were locked.
3. Remove the limit from `goal.toml`. The change is named, and it asks you to say why.

## 3. Test the checks themselves

```sh
python3.12 -I -B examples/library/process.py
```

This looks at checks that seem fine and are wrong: five rows that are only four cases, a rule that flags every early opening, and a rule that rejects any change. Predict each answer before reading it. The [walkthrough](walkthrough.md) explains how to find such cases in your own work.

With the [development tools](../../CONTRIBUTING.md) installed, add `--langfuse` to either script. It runs the same study on a temporary Langfuse server on your machine and reads every result back.

## What this example can't show

The assistant follows three fixed rules, so it always gives the same reply. A real agent varies, which is why real comparisons need several runs of each case. And nothing here shows whether fewer visitors came to the desk. That takes a [business result](../../README.md).

Want harder ones? See the [exercises](../../extras/exercises/README.md).
