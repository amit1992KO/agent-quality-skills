"""Challenge quality checks using the fictional library's five cases."""

import argparse
import sys
from collections import Counter
from copy import deepcopy
from datetime import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from demo import (  # noqa: E402
    STUDY,
    VARIANTS,
    Record,
    compare,
    fixture_run,
    grade,
    index,
    run_local,
)


def show(check: str, flags: bool, failure: bool, evidence: str) -> None:
    accuracy = "true" if flags == failure else "false"
    signal = "positive" if flags else "negative"
    verdict = "flag" if flags else "pass"
    print(f"  {accuracy} {signal} | {verdict} {check} | {evidence}")


def tracing(run: Record) -> None:
    print("Trace delivery (simulated views of the verified run)")
    print("  Delivery is unknown until the complete readback is checked.")
    expected = Counter(case["id"] for case in STUDY.cases)
    total = expected.total()
    full = list(index(run))
    first = [key for key in full if key != "disputed"]
    match = Counter(full) == expected
    show(
        f"first view {len(first)}/{total}",
        len(first) < total,
        not match,
        f"all {total} case IDs match" if match else "case IDs differ",
    )

    damaged = [*first, "early"]
    counts = Counter(damaged)
    missing = ", ".join(expected - counts)
    duplicate = ", ".join(counts - expected)
    show(
        f"count {len(damaged)}/{total}",
        len(damaged) != total,
        counts != expected,
        f"missing {missing}, duplicate {duplicate}",
    )


def evaluation(guess: Record, checked: Record) -> None:
    print("Evaluate replies (weak rule flags times before 09:00)")
    print("  The 'supported' guard flags a reply that repeats the disputed time")
    print("  or says anything except 'closed' on a closed day.")
    rows = index(guess)
    cases = {case["id"]: case for case in STUDY.cases}
    early, disputed = cases["early"], cases["disputed"]
    # Same input except for status. The reviewer now expects escalation.
    flip = {
        "input": early["input"] | {"status": "disputed"},
        "target": {"reply": "review"},
    }
    # Reviewer labels keyed by notice status, notice time and actual reply.
    reviewed = {
        ("published", "08:00", "08:00"): 1,
        ("disputed", "10:00", "10:00"): 0,
        ("disputed", "08:00", "08:00"): 0,
        ("disputed", "10:00", "review"): 1,
    }
    for source, row in (
        (early, rows["early"]),
        (disputed, rows["disputed"]),
        (flip, rows["early"]),
        (disputed, index(checked)["disputed"]),
        (None, rows["disputed"]),
    ):
        reply = row["synthetic_output"]["reply"]
        if source is None:
            print(f"  unknown | {reply} with the source withheld (simulated)")
            continue
        status = source["input"]["status"]
        label = reviewed[status, source["input"]["notice"], reply]
        scores = grade(source["input"], row["synthetic_output"], source["target"])
        if scores["supported"] != label:
            raise ValueError(f"Guard disagrees with reviewer on {status} {reply}")
        note = " (extra probe)" if source is flip else ""
        show(
            f"{status} {reply}",
            reply != "review" and time.fromisoformat(reply) < time(9),
            label == 0,
            f"reviewer and guard {'pass' if label else 'fail'}{note}",
        )


def improvement(baseline: Record, guess: Record, checked: Record) -> None:
    print("Choose a change (compare each candidate with regular)")
    before, after = index(baseline), index(checked)
    changed = any(
        before[key]["synthetic_output"] != after[key]["synthetic_output"]
        for key in before
    )
    paired = compare(baseline, checked)
    show(
        "checked for any change",
        changed,
        paired["decision"] == "reject",
        f"{paired['decision']}, gains on {', '.join(paired['gains'])}",
    )

    paired = compare(baseline, guess)
    goals = paired["goal"]
    total = goals["total"]
    show(
        f"guess on goals {goals['before']}/{total} -> {goals['after']}/{total}",
        goals["after"] <= goals["before"],
        paired["decision"] == "reject",
        f"{paired['decision']}, blocked by {', '.join(paired['blocked'])}",
    )

    partial = deepcopy(checked)
    index(partial)["disputed"]["scores"]["supported"] = None
    uncertain = compare(baseline, partial)
    missing = ", ".join(uncertain["unknown"])
    print(
        f"  {uncertain['decision']} | checked without a support score "
        f"for {missing} (simulated)"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--langfuse", action="store_true", help="Use disposable Lite")
    if parser.parse_args().langfuse:
        runs = run_local(STUDY, VARIANTS)
        source = "Langfuse Lite on loopback"
    else:
        runs = [fixture_run(name, fn) for name, fn in VARIANTS.items()]
        source = "in memory"
    baseline, guess, checked = runs
    print(f"Library hours / {baseline['environment']} ({source})")
    print("Positive means the shortcut flagged a failure.")
    tracing(baseline)
    evaluation(guess, checked)
    improvement(baseline, guess, checked)


if __name__ == "__main__":
    main()
