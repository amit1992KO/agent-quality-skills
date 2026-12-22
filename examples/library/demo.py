"""Compare two changes to a fictional library's opening-hours assistant.

Runs each version twice on five invented questions, saves the results as plain files
and asks `quality.py` for a verdict. No model, network or real library is involved.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
import tempfile
from contextlib import redirect_stdout
from copy import deepcopy
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

SKILLS = Path(__file__).resolve().parents[2] / "skills"
for skill in ("build-evals", "ship-check"):
    sys.path.insert(0, str(SKILLS / skill / "scripts"))

from local_experiment import (  # noqa: E402
    Record,
    Study,
    Task,
    checked,
    digest,
    run_local,
)
from quality import main as quality  # noqa: E402

QUALITY = Path(__file__).resolve().parent / "quality"
CHECKS = {"quality": "right-reply", "supported": "supported"}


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
    return saved


def run_studies(count: int, *, langfuse: bool = False) -> list[dict[str, Record]]:
    """Run every version `count` times. Each batch maps a version to its receipt."""
    if not langfuse:
        return [
            {name: fixture_run(name, fn) for name, fn in VARIANTS.items()}
            for _ in range(count)
        ]
    # A server can only start once per process, so one server holds every repeat.
    places = {
        f"{name} run {number}": (number - 1, name)
        for number in range(1, count + 1)
        for name in VARIANTS
    }
    batches: list[dict[str, Record]] = [{} for _ in range(count)]
    for run in run_local(STUDY, {k: VARIANTS[name] for k, (_, name) in places.items()}):
        number, name = places[run["revision"]]
        batches[number][name] = {**run, "revision": name}
    return batches


def run_study(*, langfuse: bool = False) -> dict[str, Record]:
    return run_studies(1, langfuse=langfuse)[0]


def index(run: Record) -> dict[str, Record]:
    return {row["id"]: row for row in run["rows"]}


def save_runs(folder: Path, batches: list[dict[str, Record]]) -> None:
    """Write one plain results file per version: case, run, check, value."""
    (folder / "runs").mkdir(parents=True)
    for name in ("goal.toml", "cases.csv"):
        (folder / name).write_bytes((QUALITY / name).read_bytes())
    for version in VARIANTS:
        with (folder / f"runs/{version}.csv").open("w", newline="") as stream:
            table = csv.writer(stream, lineterminator="\n")
            table.writerow(("case", "run", "check", "value"))
            for number, batch in enumerate(batches, start=1):
                rows = index(batch[version])
                for case in (c["id"] for c in STUDY.cases):
                    for score, check in CHECKS.items():
                        value = rows[case]["scores"][score]
                        table.writerow((case, number, check, value))


def judge(baseline: Record, candidate: Record) -> Record:
    """Compare two receipts and return the verdict `quality.py` prints as JSON."""
    shown = io.StringIO()
    with tempfile.TemporaryDirectory() as place, redirect_stdout(shown):
        paths = []
        for run in (baseline, candidate):
            paths.append(str(Path(place, f"{run['revision']}.json")))
            Path(paths[-1]).write_text(json.dumps(run), encoding="utf-8")
        quality(["compare", *paths, "--repeatable", "--json"])
    return json.loads(shown.getvalue())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="Keep the files in a new directory")
    parser.add_argument("--langfuse", action="store_true", help="Use disposable Lite")
    args = parser.parse_args()
    if args.out and (args.out.exists() or args.out.is_symlink()):
        parser.error("Choose a new output directory to preserve prior runs.")
    batches = run_studies(2, langfuse=args.langfuse)
    print(f"Library hours / {batches[0]['regular']['environment']}")
    with tempfile.TemporaryDirectory() as place:
        folder = (args.out or Path(place)) / "quality"
        save_runs(folder, batches)
        quality(["lock", "--folder", str(folder)])
        for candidate in ("guess", "checked"):
            print()
            quality(["compare", "regular", candidate, "--folder", str(folder)])
    if args.out:
        for number, batch in enumerate(batches, start=1):
            receipts = args.out / f"receipts/{number}"
            receipts.mkdir(parents=True)
            for name, data in batch.items():
                text = json.dumps(data, indent=2) + "\n"
                (receipts / f"{name}.json").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
