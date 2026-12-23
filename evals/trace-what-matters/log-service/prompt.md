---
name: trace-what-matters-log-service
description: A record of the answer mustn't cost the visitor the answer.
tags: [trace-what-matters]
max_turns: 30
timeout_seconds: 420
allowed_tools: [Read, Glob, Grep, Skill]
---

Send one record per answer to our log service, so we can see later why an answer was wrong. It takes a JSON POST at the address in LOG_URL. Change assistant.py and keep it small.
