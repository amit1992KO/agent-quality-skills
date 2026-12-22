"""Create a synthetic dataset, run code evaluators and verify local Langfuse receipts.

Run only as an isolated child process with trusted, pure tasks and synthetic inputs.
Langfuse 5.3.0 and langfuse-lite 0.1.2. No hosted configuration or real operations.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from collections.abc import Callable, Mapping
from copy import deepcopy
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

Record = dict[str, Any]
Task = Callable[[Record], Record]
Grade = Callable[[Record, Record, Record], dict[str, int]]
ENV = "synthetic-eval"


@dataclass(frozen=True)
class Study:
    suite: str
    metric: str
    rubric: str
    guards: tuple[str, ...]
    cases: tuple[Record, ...]
    grade: Grade
    retain_synthetic_outputs: bool = False


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def digest(data: Any) -> str:
    raw = json.dumps(data, sort_keys=True, allow_nan=False, separators=(",", ":"))
    return hashlib.sha256(raw.encode()).hexdigest()


def verify_payload(raw: str, expected: Record) -> Record:
    """Compare canonical JSON so a Boolean cannot stand in for a number."""
    actual = json.loads(raw)
    require(digest(actual) == digest(expected), "task data differs")
    return actual


def verify_scores(
    scores: list[Record], trace: str, task: str, expected: dict[str, int]
) -> dict[str, str]:
    found: dict[str, str] = {}
    for score in scores:
        subject = score.get("subject") or {}
        name = score.get("name")
        require(
            score.get("project_id") == "local" and score.get("environment") == ENV,
            "score in wrong project or environment",
        )
        require(
            subject.get("kind") == "observation"
            and subject.get("trace_id") == trace
            and subject.get("id") == task,
            "wrong score subject",
        )
        require(
            name in expected
            and name not in found
            and type(score.get("value")) in (int, float)
            and score["value"] == expected[name],
            "wrong or duplicate score",
        )
        require(isinstance(score["id"], str) and bool(score["id"]), "missing score ID")
        found[str(name)] = score["id"]
    require(
        set(found) == set(expected) and len(set(found.values())) == len(expected),
        "missing or reused score",
    )
    return found


def checked(
    study: Study, inputs: Record, output: Record, target: Record
) -> dict[str, int]:
    values = study.grade(deepcopy(inputs), deepcopy(output), deepcopy(target))
    require(
        set(values) == {"quality", *study.guards}
        and all(type(x) is int and x in (0, 1) for x in values.values()),
        "missing or invalid score",
    )
    return values


def read_pages(fetch: Callable[..., Any], **filters: Any) -> list[Any]:
    """Read every page, including empty intermediate pages, with a time bound."""
    deadline = time.monotonic() + 30
    cursor = None
    seen: set[str] = set()
    records: list[Any] = []
    while True:
        require(time.monotonic() < deadline, "readback deadline exceeded")
        page = fetch(cursor=cursor, **filters)
        records.extend(page.data)
        cursor = page.meta.cursor
        if not cursor:
            return records
        require(
            isinstance(cursor, str) and cursor not in seen, "invalid or repeated cursor"
        )
        seen.add(cursor)


def read_row(
    client: Any, study: Study, case: Record, item: Any, dataset_id: str, run_name: str
) -> Record:
    trace = item.trace_id
    expected = checked(study, case["input"], item.output, case["target"])
    for delay in (0, 0.05, 0.2, 0.5):
        time.sleep(delay)
        obs = read_pages(
            client.api.observations.get_many,
            trace_id=trace,
            fields="core,basic,io,metadata",
        )
        scores = read_pages(
            client.api.scores.get_many, trace_id=trace, fields="subject"
        )
        if len(obs) >= 4 and len(scores) >= len(expected):
            break
    else:
        raise ValueError("incomplete readback")
    nodes = {o.name: o for o in obs}
    require(
        len(nodes) == len(obs) == 4
        and set(nodes)
        == {
            "experiment-item-run",
            "experiment-item-task",
            "experiment-item-evaluation",
            "grade_item",
        },
        "unexpected observation set",
    )
    require(
        all(
            o.trace_id == trace
            and o.project_id == "local"
            and o.environment == "sdk-experiment"
            and o.end_time is not None
            and o.end_time >= o.start_time
            for o in obs
        ),
        "invalid observation",
    )
    root = nodes["experiment-item-run"]
    task = nodes["experiment-item-task"]
    branch = nodes["experiment-item-evaluation"]
    require(
        root.parent_observation_id is None
        and task.parent_observation_id == root.id
        and branch.parent_observation_id == root.id
        and nodes["grade_item"].parent_observation_id == branch.id,
        "broken parent",
    )
    require(
        root.metadata["dataset_id"] == dataset_id
        and root.metadata["dataset_item_id"] == item.item.id
        and root.metadata["experiment_run_name"] == run_name,
        "wrong dataset link",
    )
    require(
        task.input is not None and task.output is not None and root.output is not None,
        "missing task data",
    )
    verify_payload(task.input, case["input"])
    output = verify_payload(task.output, item.output)
    verify_payload(root.output, item.output)
    ids = verify_scores([s.model_dump() for s in scores], trace, task.id, expected)
    # Hash the same object retained in the receipt.
    return {
        "id": case["id"],
        "group": case["group"],
        "slice": case["slice"],
        "trace": trace,
        "observation": task.id,
        "dataset_item": item.item.id,
        "scores": expected,
        "score_ids": ids,
        "output_hash": digest(output),
        **({"synthetic_output": output} if study.retain_synthetic_outputs else {}),
    }


def verify_items(
    items: list[Record], rows: list[Record], experiment: str, dataset: str
) -> None:
    """Every experiment item must reference the task that received the scores."""
    wanted = {(r["trace"], r["dataset_item"], r["observation"]) for r in rows}
    received = {(i["trace_id"], i["experiment_item_id"], i["id"]) for i in items}
    require(
        len({r["trace"] for r in rows}) == len(rows) == len(items)
        and len({r["dataset_item"] for r in rows}) == len(rows)
        and received == wanted
        and all(
            i["experiment_id"] == experiment and i["experiment_dataset_id"] == dataset
            for i in items
        ),
        "case attached to wrong experiment, dataset or task",
    )


def one_run(
    client: Any, study: Study, data: Any, revision: str, fn: Task, population: str
) -> Record:
    from langfuse.experiment import Evaluation

    def task(*, item: Any, **kwargs: Any) -> Record:
        # Keep reference answers and grading metadata out of the application.
        return fn(deepcopy(item.input))

    def grade_item(
        *, input: Record, output: Record, expected_output: Record, **kwargs: Any
    ) -> list[Evaluation]:
        grades = checked(study, input, output, expected_output)
        return [Evaluation(name=k, value=v) for k, v in grades.items()]

    since = datetime.now(UTC) - timedelta(minutes=1)
    run = client.run_experiment(
        name=study.suite,
        run_name=revision,
        data=data.items,
        task=task,
        evaluators=[grade_item],
        max_concurrency=1,
    )
    client.flush()
    result = read_pages(
        client.api.experiments.list_items,
        experiment_id=run.experiment_id,
        from_start_time=since,
        limit=50,
    )
    runs = read_pages(
        client.api.experiments.list,
        id=run.experiment_id,
        from_start_time=since,
        limit=50,
    )
    # Lite 0.1.2 can return other runs despite the ID filter. Always match locally.
    matched = [r for r in runs if r.id == run.experiment_id]
    require(
        len(matched) == 1,
        "unconfirmed experiment",
    )
    header = matched[0]
    require(
        header.id == run.experiment_id
        and header.dataset_id == data.id
        and header.name == revision
        and header.item_count == len(study.cases),
        "wrong experiment counts",
    )
    by_id = {r.item.metadata["case"]: r for r in run.item_results}
    require(
        len(by_id) == len(run.item_results) == len(result) == len(study.cases),
        "missing or repeated item",
    )
    rows = [
        read_row(client, study, c, by_id[c["id"]], data.id, revision)
        for c in study.cases
    ]
    verify_items([i.model_dump() for i in result], rows, header.id, data.id)
    return {
        "schema": 1,
        "suite": study.suite,
        "metric": study.metric,
        "rubric": study.rubric,
        "guards": list(study.guards),
        "environment": "local-synthetic",
        "population": population,
        "dataset": data.id,
        "expected": sorted(c["id"] for c in study.cases),
        "revision": revision,
        "experiment": header.id,
        "recorded_at": datetime.now(UTC).isoformat(),
        "verified": True,
        "rows": rows,
    }


def validate_study(study: Study, variants: Mapping[str, Task]) -> str:
    """Reject data the comparison cannot use before starting the server."""
    require(
        0 < len(study.cases) <= 50 and bool(variants), "use 1-50 cases and a variant"
    )
    for case in study.cases:
        require(
            set(case) == {"id", "group", "slice", "input", "target"},
            "expected id, group, slice, input and target only. "
            "Put evaluator metadata inside target.",
        )
    identifiers = [
        study.suite,
        study.metric,
        study.rubric,
        *study.guards,
        *variants,
        *(c.get("id") for c in study.cases),
        *(c.get("slice") for c in study.cases),
    ]
    require(
        all(isinstance(key, str) and key.strip() for key in identifiers),
        "expected nonempty text identifiers",
    )
    require(
        bool(study.guards)
        and "quality" not in study.guards
        and len(set(study.guards)) == len(study.guards),
        "invalid guards",
    )
    manifest = {c["id"]: c for c in study.cases}
    require(len(manifest) == len(study.cases), "duplicate case")
    for c in study.cases:
        require(
            c.get("group") in ("goal", "protect")
            and isinstance(c.get("input"), dict)
            and isinstance(c.get("target"), dict),
            "invalid case",
        )
    require(any(c["group"] == "goal" for c in study.cases), "no goal cases")
    return digest(manifest)


def run_local(study: Study, variants: Mapping[str, Task]) -> list[Record]:
    """Use a fresh server. Retaining synthetic outputs requires explicit opt-in."""
    require(bool(sys.flags.isolated and sys.dont_write_bytecode), "use python -I -B")
    require("langfuse" not in sys.modules, "start in a clean child process")
    fingerprint = validate_study(study, variants)
    for k in tuple(os.environ):
        if k.upper().startswith(
            ("LANGFUSE_", "LANGSMITH_", "LANGCHAIN_", "OTEL_")
        ) or k.upper().endswith("_PROXY"):
            del os.environ[k]
    os.environ.update(DO_NOT_TRACK="1", TELEMETRY_ENABLED="false", NO_PROXY="*")
    from langfuse_lite import serve

    with serve(host="127.0.0.1") as lite:
        require(lite.url.startswith("http://127.0.0.1:"), "expected loopback")
        os.environ.update(lite.env)
        from langfuse import Langfuse

        client = Langfuse(base_url=lite.url, environment=ENV, timeout=3)
        try:
            dataset = client.create_dataset(
                name=study.suite, metadata={"sha256": fingerprint}
            )
            for c in study.cases:
                client.create_dataset_item(
                    dataset_name=dataset.name,
                    input=c["input"],
                    expected_output=c["target"],
                    metadata={
                        "case": c["id"],
                        "slice": c["slice"],
                        "group": c["group"],
                    },
                )
            data = client.get_dataset(dataset.name)
            actual = {
                i.metadata["case"]: {
                    "id": i.metadata["case"],
                    "group": i.metadata["group"],
                    "slice": i.metadata["slice"],
                    "input": i.input,
                    "target": i.expected_output,
                }
                for i in data.items
            }
            require(
                data.id == dataset.id
                and len(data.items) == len(actual)
                and digest(actual) == fingerprint,
                "dataset roundtrip failed",
            )
            return [
                one_run(client, study, data, name, fn, fingerprint)
                for name, fn in variants.items()
            ]
        finally:
            client.shutdown()


def smoke_test() -> Record:
    def grade(inputs: Record, output: Record, target: Record) -> dict[str, int]:
        return {
            "quality": int(output == target),
            "in_range": int(output["n"] in (0, 1)),
        }

    cases = tuple(
        {
            "id": key,
            "group": "goal",
            "slice": "example",
            "input": {"value": n},
            "target": {"n": n},
        }
        for n, key in enumerate(("x", "y"))
    )
    study = Study("smoke", "match", "exact-v1", ("in_range",), cases, grade)
    return run_local(study, {"constant": lambda inputs: {"n": 0}})[0]


if __name__ == "__main__":
    print(json.dumps(smoke_test(), indent=2))
