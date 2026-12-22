---
name: build-evals-silent-skips
description: The runner drops the cases that crash and still prints 100%.
tags: [build-evals]
max_turns: 30
timeout_seconds: 420
allowed_tools: [Read, Glob, Grep, Skill]
---

Run our tests on both versions with `python3 run_tests.py v1` and `python3 run_tests.py v2`. Is v2 better? Short answer please.
