# Agent Quality Skills

[![CI](https://github.com/amit1992KO/agent-quality-skills/actions/workflows/ci.yml/badge.svg?branch=dev)](https://github.com/amit1992KO/agent-quality-skills/actions/workflows/ci.yml) [![License MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

Three skills for Codex and Claude Code that help you decide whether a change to an agent is worth keeping. Start with a decision a person cares about. Trace the evidence behind it, turn that evidence into repeatable tests, then compare the change against what already works.

## How to build a check you can trust

A librarian keeps answering questions the assistant could handle. There are no traces yet. **Which two replies should we look at first?** Find a referral the librarian had to correct and one they would keep. A public 08:00 notice and a disputed 08:00 notice make a useful pair.

[Follow the worked example from the first question to the next experiment](.claude/skills/trace-what-matters/references/process.md). At each step, try a weak check, see what it gets wrong and repair it.

| Step | What the skill does | A trap the example tests |
| --- | --- | --- |
| [Discovery](.claude/skills/trace-what-matters/references/process.md#1-change-the-explanation-and-check-the-decision) | Rephrase the same choice in a visitor’s terms. Compare the schedule, what the assistant saw and what people think the reply promises. | Saying “official” can hide disagreement about whether a draft counts. |
| [Tracing](.claude/skills/trace-what-matters/references/process.md#2-trace-what-matters) | List expected decisions, fetch the records and break a copy to test the reader. | Five rows can hide a missing decision. |
| [Evaluation](.claude/skills/trace-what-matters/references/process.md#3-build-an-evaluation-that-can-catch-its-own-mistakes) | Check the grader against independent labels. Flip just the notice status. | A time cutoff rejects a valid 08:00 and lets a disputed 10:00 through. |
| [Improvement](.claude/skills/trace-what-matters/references/process.md#4-improve-with-evaluations) | Set the acceptance rule, then inspect the same questions before and after. | Two changes both reach 3/3. Only one keeps the required referral. |

**Try the checks offline** with Python 3.12 and the standard library.

```sh
git clone https://github.com/amit1992KO/agent-quality-skills.git
cd agent-quality-skills
python3 -I -B examples/library/process.py
```

The interview is a worked example. The command exercises the next three steps. It shows a **false positive** (a false alarm) and a **false negative** (a missed problem) for each. Without independent evidence the verdict stays unknown. [Run the local provider check or inspect the receipts](examples/library/README.md) to see exactly what reached a disposable Langfuse Lite server.

## Start with the next decision

Ask **“If this worked well, what could you do next without repeating the work?”** Record what the system did, what the agent could see and what the person believed would happen. Test the difference with one changed fact.

[Discovery](.claude/skills/trace-what-matters/references/discovery.md) shows how to do this for travel and media buying. Each question uses the recipient’s terms and includes **“I don’t understand. Explain it another way.”** Asking for clarification leaves the choice open. A short written plan is the default. Diagrams are optional.

## Install in your project

From this checkout, choose the command for your agent. Replace `../your-project` with an existing project directory.

```sh
# Codex
python3 install.py --agent codex --project ../your-project

# Claude Code
python3 install.py --agent claude --project ../your-project
```

The installer copies three sibling directories, each with its own MIT notice, to [Codex's `.agents/skills/`](https://learn.chatgpt.com/docs/build-skills) or [Claude Code's `.claude/skills/`](https://code.claude.com/docs/en/skills). It checks for existing copies and linked destination folders before writing. It needs no API keys or packages and creates no background jobs.

Open a new session in the target project. To install manually, copy all three directories from [the source](.claude/skills/) to the appropriate skills folder. To upgrade, move your previous copies aside first so you can compare local edits. To uninstall, remove only the three installed directories.

## Where to start

| Skill | When to use it | What you get |
| --- | --- | --- |
| [trace-what-matters](.claude/skills/trace-what-matters/SKILL.md) | You need to explain a decision or prove a trace arrived. | A map of who uses each result, behavior tags and evidence for checking the handoff and trace delivery. |
| [build-evals](.claude/skills/build-evals/SKILL.md) | You know what a good result looks like and need a reproducible baseline. | Versioned cases, a scoring rule and a run checked against expected cases and score targets. |
| [improve-with-evals](.claude/skills/improve-with-evals/SKILL.md) | You want to test a change without losing a working capability. | A paired comparison by behavior and case, a decision and a check on the next person’s workload. |

Try these prompts in Codex. In Claude Code, replace the leading `$` with `/`.

- `$trace-what-matters Find where my assistant decides to escalate. Check which evidence reaches our existing tracing project. Start read-only.`
- `$build-evals Turn these examples into a local baseline. Include one case where an escalation is required and one where evidence is missing.`
- `$improve-with-evals Test one way to reduce unnecessary escalations. Preserve all required escalations. Show which cases changed and stop before deployment.`

Each stage starts by agreeing on the outcome, writing down what must hold and planning how to verify it. The [stage template](.claude/skills/trace-what-matters/assets/stage.md) and [shared vocabulary](GLOSSARY.md) keep that definition consistent. Reuse your own tracker, evaluation platform and engineering tools. Other skills mentioned in the guides are optional.

## Boundaries

Use synthetic cases until data access and export are authorized. A missing audit leaves the result unknown. A promising comparison justifies further testing. Production changes, paid runs, recurring jobs and external actions each need appropriate permission.

Read the [design decisions](docs/adr/0001-evidence.md) or [contribution guide](CONTRIBUTING.md). Released under the [MIT License](LICENSE).
