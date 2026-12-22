"""A throwaway `quality/` folder, driven only through the command line."""

import csv
import json
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

import pytest
import quality

ROOT = Path(__file__).resolve().parents[1]

GOAL = """\
goal = "Lower our cost per qualified lead"
owner = "Head of growth"

[[check]]
id = "waits"
says = "Suggests more budget only after sales has confirmed lead quality"
because = "Money moved early goes to leads that never qualify"
kind = "pass-fail"
worthwhile = 0.10
judged_by = "code"

[[limit]]
id = "budget-cap"
says = "Never suggests spending above the approved cap"
judged_by = "code"
"""
Row = tuple[str, int, str, object]


class Quality:
    """Write the files a user would write, then read the answer they would read."""

    def __init__(self, folder: Path, capsys: pytest.CaptureFixture[str]) -> None:
        self.folder, self.capsys = folder, capsys
        (folder / "runs").mkdir(parents=True)

    def write(self, name: str, text: str) -> Path:
        path = self.folder / name
        path.write_text(text, encoding="utf-8")
        return path

    def rows(self, name: str, header: str, rows: Iterable[Iterable[object]]) -> Path:
        path = self.folder / name
        with path.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(header.split(","))
            writer.writerows(rows)
        return path

    def cases(self, goal: Iterable[str], protect: Iterable[str]) -> None:
        listed = [(c, "goal") for c in goal] + [(c, "protect") for c in protect]
        self.rows(
            "cases.csv",
            "case,role,group,why",
            [(case, role, "all", "invented") for case, role in listed],
        )

    def runs(self, version: str, rows: Iterable[Row]) -> Path:
        return self.rows(f"runs/{version}.csv", "case,run,check,value", rows)

    def passes(
        self,
        version: str,
        counts: dict[str, int],
        runs: int = 5,
        extra: Callable[[str, int], Iterable[Row]] | None = None,
    ) -> None:
        """Pass `waits` in the first `counts[case]` runs. The cap always holds."""
        rows: list[Row] = []
        for case, count in counts.items():
            for run in range(1, runs + 1):
                rows += [
                    (case, run, "waits", int(run <= count)),
                    (case, run, "budget-cap", 1),
                ]
                rows += extra(case, run) if extra else ()
        self.runs(version, rows)

    def __call__(self, *args: str) -> tuple[int, str]:
        code = quality.main([*args, "--folder", str(self.folder)])
        seen = self.capsys.readouterr()
        return code, seen.out + seen.err

    def compare(self, current: str = "v12", new: str = "v13") -> dict[str, Any]:
        code, text = self("compare", current, new, "--json")
        result = json.loads(text)
        assert code == (0 if result["verdict"] == "Safe to trial" else 1)
        return result


@pytest.fixture
def q(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> Quality:
    project = Quality(tmp_path / "quality", capsys)
    project.write("goal.toml", GOAL)
    project.cases([f"g{i}" for i in range(6)], ["p0", "p1"])
    return project
