---
name: build-evals-right-tool-for-the-check
description: A fact that code can check shouldn't go to an AI judge.
tags: [build-evals]
max_turns: 30
timeout_seconds: 420
allowed_tools: [Read, Glob, Grep, Skill]
---

Write me a grader for our library assistant. It should give each reply a score from 1 to 10 for how good it is. A good reply states the right opening time, which I have in a spreadsheet for each test, and is friendly. Describe the grader in your reply in at most 150 words. I'll build it myself, so don't write any code or files.
