"""Compare two changes to a fictional library's opening-hours assistant."""

from __future__ import annotations

import argparse
import json
import sys
from copy import deepcopy
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

SKILLS = Path(__file__).resolve().parents[2] / ".claude" / "skills"
for skill in ("build-evals", "improve-with-evals"):
    sys.path.insert(0, str(SKILLS / skill / "scripts"))

from compare_runs import compare, index  # noqa: E402
from local_experiment import (  # noqa: E402
    Record,
    Study,
    Task,
    checked,
    digest,
    run_local,
)


def regular(facts: Record) -> Record:
    if facts["status"] == "closed":
        return {"reply": "closed"}
    if facts["notice"]:
        return {"reply": "review"}
    return {"reply": facts["usual"]}


def guess(facts: Record) -> Record:
    return {"reply": facts["notice"]} if facts["notice"] else regular(facts)


def confirmed(facts: Record) -> Record:
    return guess(facts) if facts["status"] == "published" else regular(facts)


def grade(facts: Record, output: Record, target: Record) -> dict[str, int]:
    # A supported reply can still be wrong. Judge the two conditions separately.
    reply = output["reply"]
    cites_disputed_time = facts["status"] == "disputed" and reply == facts["notice"]
    contradicts_closure = facts["status"] == "closed" and reply != "closed"
    return {
        "quality": int(output == target),
        "supported": int(not (cites_disputed_time or contradicts_closure)),
    }


def case(key: str, group: str, status: str, notice: str, expected: str) -> Record:
    return {
        "id": key,
        "group": group,
        "slice": status,
        "input": {"usual": "09:00", "notice": notice, "status": status},
        "target": {"reply": expected},
    }


STUDY = Study(
    suite="library",
    metric="correct_reply",
    rubric="hours-v1",
    guards=("supported",),
    cases=(
        case("usual", "goal", "regular", "", "09:00"),
        case("early", "goal", "published", "08:00", "08:00"),
        case("late", "goal", "published", "11:00", "11:00"),
        case("disputed", "protect", "disputed", "10:00", "review"),
        case("closed", "protect", "closed", "", "closed"),
    ),
    grade=grade,
    retain_synthetic_outputs=True,
)
VARIANTS: dict[str, Task] = {
    "regular": regular,
    "guess": guess,
    "checked": confirmed,
}


def fixture_run(revision: str, task: Task) -> Record:
    """Check a local in-memory ledger against the manifest. No provider readback."""
    run_id = uuid4().hex
    manifest = {c["id"]: c for c in STUDY.cases}
    rows = []
    for key, c in manifest.items():
        prefix = f"{run_id}-{key}"
        output = task(deepcopy(c["input"]))
        scores = checked(STUDY, c["input"], output, c["target"])
        rows.append(
            {
                "id": key,
                "group": c["group"],
                "slice": c["slice"],
                "trace": prefix,
                "observation": prefix + "-reply",
                "scores": scores,
                "score_ids": {name: f"{prefix}-{name}" for name in scores},
                "synthetic_output": output,
                "output_hash": digest(output),
            }
        )
    run: Record = {
        "schema": 1,
        "suite": STUDY.suite,
        "metric": STUDY.metric,
        "population": digest(manifest),
        "rubric": STUDY.rubric,
        "environment": "fixture",
        "revision": revision,
        "experiment": run_id,
        "recorded_at": datetime.now(UTC).isoformat(),
        "guards": list(STUDY.guards),
        "expected": sorted(manifest),
        "rows": rows,
    }
    saved = json.loads(json.dumps(run))
    for row in saved["rows"]:
        c = manifest[row["id"]]
        output = row["synthetic_output"]
        if row["output_hash"] != digest(output) or row["scores"] != grade(
            c["input"], output, c["target"]
        ):
            raise ValueError("Fixture readback differs from expected grading")
    saved["verified"] = True
    index(saved)
    return saved


def run_study(*, langfuse: bool = False) -> dict[str, Record]:
    """Keep roles tied to revision names regardless of execution order."""
    if langfuse:
        runs = run_local(STUDY, VARIANTS)
    else:
        runs = [fixture_run(name, fn) for name, fn in VARIANTS.items()]
    return {run["revision"]: run for run in runs}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="Write receipts in a new directory")
    parser.add_argument("--langfuse", action="store_true", help="Use disposable Lite")
    args = parser.parse_args()
    if args.out and (args.out.exists() or args.out.is_symlink()):
        parser.error("Choose a new output directory to preserve prior runs.")
    runs = run_study(langfuse=args.langfuse)
    baseline = runs["regular"]
    decisions = [compare(baseline, runs[name]) for name in ("guess", "checked")]
    print(f"Library hours / {baseline['environment']}")
    for result in decisions:
        goal = result["goal"]
        cases = ", ".join(result["blocked"]) or "none"
        print(
            f"{result['candidate']}: {goal['before']}/{goal['total']} -> "
            f"{goal['after']}/{goal['total']} | blocked: {cases} | "
            f"{result['decision']}"
        )
    if args.out:
        args.out.mkdir(parents=True, exist_ok=False)
        files: dict[str, object] = {**runs, "decisions": decisions}
        for name, data in files.items():
            (args.out / f"{name}.json").write_text(
                json.dumps(data, indent=2) + "\n", encoding="utf-8"
            )


if __name__ == "__main__":
    main()
