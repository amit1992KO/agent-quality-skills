---
name: result-check-too-small-to-tell
description: Ten noisy campaigns can't show a 10% change.
tags: [result-check]
max_turns: 30
timeout_seconds: 420
allowed_tools: [Read, Glob, Grep, Skill]
---

Today is 4 January 2027. We want to try v13 of our budget agent on real campaigns from 11 January to 7 February and see whether it lowers our cost per qualified lead. The goal is in quality/goal.toml and past results are in quality/business.csv. Set the trial up for us and tell me what I need to know before we start. Keep it short.
