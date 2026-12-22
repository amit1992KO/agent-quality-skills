"""Compare complete, fixed, binary evaluations. Never deploy or edit history."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

Record = dict[str, Any]


def require(condition: bool, reason: str) -> None:
    if not condition:
        raise ValueError(reason)


def text_id(value: Any) -> str:
    require(isinstance(value, str) and bool(value.strip()), "missing identifier")
    return value


def load_receipt(raw: str) -> Record:
    def unique_keys(pairs: list[tuple[str, Any]]) -> Record:
        record = dict(pairs)
        require(len(record) == len(pairs), "duplicate JSON field")
        return record

    data = json.loads(raw, object_pairs_hook=unique_keys)
    require(isinstance(data, dict), "expected a JSON object")
    return data


def index(run: Record) -> dict[str, Record]:
    require(
        type(run.get("schema")) is int and run["schema"] == 1,
        "unsupported receipt schema",
    )
    require(run.get("verified") is True, "unverified run")
    for k in (
        "suite",
        "metric",
        "population",
        "rubric",
        "environment",
        "revision",
        "experiment",
        "recorded_at",
    ):
        text_id(run.get(k))
    require(
        datetime.fromisoformat(run["recorded_at"]).tzinfo is not None, "missing offset"
    )
    for k in ("guards", "expected"):
        values = run[k]
        require(
            isinstance(values, list)
            and bool(values)
            and len({text_id(x) for x in values}) == len(values),
            f"invalid {k}",
        )
    require("quality" not in run["guards"], "primary score reused as guard")
    names = {"quality", *run["guards"]}
    rows: dict[str, Record] = {}
    for row in run["rows"]:
        key = text_id(row["id"])
        require(key not in rows, "duplicate case")
        require(row["group"] in ("goal", "protect"), "unknown group")
        text_id(row["slice"])
        if "synthetic_output" in row:
            output = row["synthetic_output"]
            require(isinstance(output, dict), "invalid retained output")
            raw = json.dumps(
                output, sort_keys=True, allow_nan=False, separators=(",", ":")
            )
            require(
                hashlib.sha256(raw.encode()).hexdigest() == row.get("output_hash"),
                "retained output differs from verified hash",
            )
        scores = row["scores"]
        require(names == set(scores) == set(row["score_ids"]), "missing or extra score")
        require(
            all(v is None or (type(v) is int and v in (0, 1)) for v in scores.values()),
            "expected 0, 1 or null",
        )
        rows[key] = row
    require(set(rows) == set(run["expected"]), "missing or extra case")
    require(any(r["group"] == "goal" for r in rows.values()), "no goal cases")
    return rows


def _guard_report(pairs: dict[str, tuple[int | None, int | None]]) -> Record:
    """Count known failures on either side. A change needs both scores."""
    cases = pairs.items()
    return {
        "total": len(pairs),
        "baseline_failures": [key for key, (old, _) in cases if old == 0],
        "candidate_failures": [key for key, (_, new) in cases if new == 0],
        "introduced": [key for key, pair in cases if pair == (1, 0)],
        "persistent": [key for key, pair in cases if pair == (0, 0)],
        "resolved": [key for key, pair in cases if pair == (0, 1)],
        "baseline_unknown": [key for key, (old, _) in cases if old is None],
        "candidate_unknown": [key for key, (_, new) in cases if new is None],
    }


def compare(base: Record, candidate: Record, minimum_gain: int = 1) -> Record:
    """Reject harm before comparing goal counts. Never infer statistical certainty."""
    require(type(minimum_gain) is int and minimum_gain > 0, "invalid minimum gain")
    a, b = index(base), index(candidate)
    for k in ("suite", "population", "rubric", "metric", "environment", "guards"):
        require(base[k] == candidate[k], f"changed {k} requires a new comparison")
    require(base["experiment"] != candidate["experiment"], "same experiment")
    require(a.keys() == b.keys(), "unpaired cases")
    both = [*a.values(), *b.values()]
    for k in ("trace", "observation"):
        require(len({text_id(r[k]) for r in both}) == len(both), f"reused {k}")
    ids = [text_id(v) for row in both for v in row["score_ids"].values()]
    require(len(set(ids)) == len(ids), "reused score")
    gains, losses, unknown, blocked, remaining = [], [], [], [], []
    goal = Counter(total=0, before=0, after=0)
    slices: dict[str, Counter[str]] = {}
    case_ids = sorted(a)
    for key in case_ids:
        old, new = a[key], b[key]
        require(all(old[k] == new[k] for k in ("group", "slice")), "changed case group")
        left, right = old["scores"], new["scores"]
        x, y = left["quality"], right["quality"]
        if None in (*left.values(), *right.values()):
            unknown.append(key)
        if any(right[k] == 0 for k in base["guards"]) or (
            new["group"] == "protect" and y == 0
        ):
            blocked.append(key)
        if (x, y) == (1, 0):
            losses.append(key)
        if new["group"] == "goal":
            tally = Counter(total=1, before=int(x == 1), after=int(y == 1))
            goal.update(tally)
            slices.setdefault(new["slice"], Counter()).update(tally)
            if (x, y) == (0, 1):
                gains.append(key)
            if y == 0:
                remaining.append(key)
    if blocked or losses:
        decision = "reject"
    elif unknown:
        decision = "inconclusive"
    elif len(gains) < minimum_gain:
        decision = "insufficient_gain"
    else:
        decision = "promising"
    return {
        "decision": decision,
        "baseline": base["revision"],
        "candidate": candidate["revision"],
        "minimum_gain": minimum_gain,
        "goal": dict(goal),
        "by_slice": slices,
        "by_guard": {
            name: _guard_report(
                {
                    key: (a[key]["scores"][name], b[key]["scores"][name])
                    for key in case_ids
                }
            )
            for name in base["guards"]
        },
        "gains": gains,
        "losses": losses,
        "blocked": blocked,
        "unknown": unknown,
        "remaining": remaining,
        "experiments": [base["experiment"], candidate["experiment"]],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--minimum-gain", type=int, default=1)
    args = parser.parse_args()
    try:
        result = compare(
            load_receipt(args.baseline.read_text(encoding="utf-8")),
            load_receipt(args.candidate.read_text(encoding="utf-8")),
            args.minimum_gain,
        )
    except (KeyError, TypeError, AttributeError, ValueError, OSError) as error:
        parser.error(f"cannot compare these receipts ({type(error).__name__})")
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["decision"] == "promising" else 1)


if __name__ == "__main__":
    main()
