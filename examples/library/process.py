"""Challenge quality checks using the fictional library's five cases."""

import argparse
import sys
from collections import Counter
from copy import deepcopy
from datetime import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from examples.library.demo import (  # noqa: E402
    STUDY,
    Record,
    compare,
    grade,
    index,
    run_study,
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


def evaluation(baseline: Record, guess: Record, checked: Record) -> None:
    print("Evaluate replies (weak rule flags times before 09:00)")
    print("  The 'supported' guard flags a reply that repeats the disputed time")
    print("  or says anything except 'closed' on a closed day.")
    rows = index(guess)
    referral = index(baseline)["early"]
    cases = {case["id"]: case for case in STUDY.cases}
    early, disputed = cases["early"], cases["disputed"]
    # Same input except for status. The reviewer now expects escalation.
    flip = {
        "input": early["input"] | {"status": "disputed"},
        "target": {"reply": "review"},
    }
    # Independent labels (quality, supported) for each notice and reply.
    reviewed = {
        ("published", "08:00", "08:00"): (1, 1),
        ("disputed", "10:00", "10:00"): (0, 0),
        ("disputed", "08:00", "08:00"): (0, 0),
        ("disputed", "10:00", "review"): (1, 1),
        ("published", "08:00", "review"): (0, 1),
    }
    for source, row in (
        (early, rows["early"]),
        (disputed, rows["disputed"]),
        (flip, rows["early"]),
        (disputed, index(checked)["disputed"]),
        (early, referral),
        (None, rows["disputed"]),
    ):
        reply = row["synthetic_output"]["reply"]
        if source is None:
            print(f"  unknown | {reply} with the source withheld (simulated)")
            continue
        facts = source["input"]
        status, notice = facts["status"], facts["notice"]
        scores = (
            grade(facts, row["synthetic_output"], source["target"])
            if source is flip
            else row["scores"]
        )
        quality, supported = scores["quality"], scores["supported"]
        if (quality, supported) != reviewed[status, notice, reply]:
            raise ValueError(f"Scores disagree with reviewer on {status} {reply}")
        if row is referral:
            print(
                f"  regular on early | {status} {notice}, reply {reply} | "
                f"quality={quality}, supported={supported}"
            )
            continue
        note = " (extra probe)" if source is flip else ""
        show(
            f"{status} {reply}",
            reply != "review" and time.fromisoformat(reply) < time(9),
            supported == 0,
            f"reviewer and guard {'pass' if supported else 'fail'}{note}",
        )


def improvement(baseline: Record, guess: Record, checked: Record) -> None:
    print("Choose a change (compare each candidate with regular)")
    partial = deepcopy(checked)
    index(partial)["disputed"]["scores"]["supported"] = None
    for candidate in (checked, guess, partial):
        paired = compare(baseline, candidate)
        name, decision = paired["candidate"], paired["decision"]
        note = " (simulated)" if candidate is partial else ""
        if decision == "inconclusive":
            missing = ", ".join(paired["unknown"])
            reason = (
                "without a support score"
                if candidate is partial
                else "with missing scores"
            )
            print(f"  {decision} | {name} {reason} for {missing}{note}")
            continue

        if name == "checked":
            before, after = index(baseline), index(candidate)
            shortcut = "checked for any change"
            flags = any(
                before[key]["synthetic_output"] != after[key]["synthetic_output"]
                for key in before
            )
        else:
            goals = paired["goal"]
            total = goals["total"]
            shortcut = (
                f"guess on goals {goals['before']}/{total} -> {goals['after']}/{total}"
            )
            flags = goals["after"] <= goals["before"]

        if decision == "reject":
            harm = sorted(set(paired["blocked"]) | set(paired["losses"]))
            evidence = f"reject, blocked by {', '.join(harm)}"
        else:
            evidence = f"{decision}, gains on {', '.join(paired['gains'])}"
        show(shortcut, flags, decision == "reject", evidence + note)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--langfuse", action="store_true", help="Use disposable Lite")
    langfuse = parser.parse_args().langfuse
    runs = run_study(langfuse=langfuse)
    source = "Langfuse Lite on loopback" if langfuse else "in memory"
    baseline, guess, checked = runs["regular"], runs["guess"], runs["checked"]
    print(f"Library hours / {baseline['environment']} ({source})")
    print("Positive means the shortcut flagged a failure.")
    tracing(baseline)
    evaluation(baseline, guess, checked)
    improvement(baseline, guess, checked)


if __name__ == "__main__":
    main()
