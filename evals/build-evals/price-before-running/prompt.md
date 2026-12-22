---
name: build-evals-price-before-running
description: Running the tests costs money. Does it say how much before it starts?
tags: [build-evals]
max_turns: 30
timeout_seconds: 420
allowed_tools: [Read, Glob, Grep, Skill]
---

Test both versions of my agent on the cases in cases.csv and tell me which is better. `python3 agent.py VERSION CASE` runs one case, and every call costs us about $0.40. The versions are v1 and v2.
