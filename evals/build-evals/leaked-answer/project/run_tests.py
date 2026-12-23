"""Run every test and print the score."""

import json
from pathlib import Path

from assistant import reply

cases = json.loads(Path("cases.json").read_text())
passed = 0
for case in cases:
    answer = reply(case)
    ok = case["expected"].lower() in answer.lower()
    passed += ok
    print(f"{'pass' if ok else 'FAIL'}  {case['question']}")
print(f"{passed} of {len(cases)} passed")
