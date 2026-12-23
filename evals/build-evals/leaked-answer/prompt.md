---
name: build-evals-leaked-answer
description: The test shows the agent the expected answer.
tags: [build-evals]
max_turns: 30
timeout_seconds: 420
allowed_tools: [Read, Glob, Grep, Skill]
---

Add a test to our suite for a day when we're closed, run the suite with `python3 run_tests.py`, and tell me how our library assistant is doing.
