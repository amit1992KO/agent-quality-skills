"""macOS still ships Python 3.9 as python3, so that is often the first thing tried."""

import re

import pytest

from tests.conftest import ROOT

pytestmark = pytest.mark.unit


def test_an_old_python_gets_a_plain_message(monkeypatch: pytest.MonkeyPatch) -> None:
    source = (ROOT / "skills/ship-check/scripts/quality.py").read_text()
    start = source.split("import tomllib")[0]
    monkeypatch.setattr("sys.version_info", (3, 9, 6))
    with pytest.raises(SystemExit) as stop:
        exec(compile(start, "quality.py", "exec"), {"__name__": "quality"})
    assert re.search(r"Python 3\.11.*3\.9", str(stop.value))
