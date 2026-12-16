# Agent Quality Skills

[![CI](https://github.com/amit1992KO/agent-quality-skills/actions/workflows/ci.yml/badge.svg?branch=dev)](https://github.com/amit1992KO/agent-quality-skills/actions/workflows/ci.yml) [![License MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

Three skills for Codex and Claude Code that help you decide whether a change to an agent is worth keeping. Start with a decision a person cares about. Trace the evidence behind it, turn that evidence into repeatable tests, then compare the change against what already works.

## Try a five-case example

A library assistant sends every schedule change to a librarian. You want it to answer more questions directly. Two proposed rules both raise the score from **1/3 to 3/3** on ordinary questions. Would you ship either?

Run this with Python 3.12. The default example works offline with the standard library.

```sh
git clone https://github.com/amit1992KO/agent-quality-skills.git
cd agent-quality-skills
python3 -I -B examples/library/demo.py
```

| Candidate | Correct answers | Disputed opening time | Closed day | Decision |
| --- | --- | --- | --- | --- |
| Trust every notice | 3/3 | Gives visitors an unconfirmed time | Correct | **Reject** |
| Require a published notice | 3/3 | Asks for review | Correct | **Promising** |

The two protected cases decide which rule deserves more testing. [Walk through the example](examples/library/README.md) to see the spec, the ticket, the saved comparison and the check that catches missing evidence. You can also run it against a disposable Langfuse Lite server.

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
| [trace-what-matters](.claude/skills/trace-what-matters/SKILL.md) | You need to explain a decision or prove a trace arrived. | A workflow map, evidence requirements and a plan for testing delivery and recovery. |
| [build-evals](.claude/skills/build-evals/SKILL.md) | You know what a good result looks like and need a reproducible baseline. | Versioned cases, a scoring rule and a run checked against expected cases and score targets. |
| [improve-with-evals](.claude/skills/improve-with-evals/SKILL.md) | You want to test a change without losing a working capability. | A paired comparison, a decision and the next outcome to check. |

Try these prompts in Codex. In Claude Code, replace the leading `$` with `/`.

- `$trace-what-matters Find where my assistant decides to escalate. Check which evidence reaches our existing tracing project. Start read-only.`
- `$build-evals Turn these examples into a local baseline. Include one case where an escalation is required and one where evidence is missing.`
- `$improve-with-evals Test one way to reduce unnecessary escalations. Preserve all required escalations. Show which cases changed and stop before deployment.`

Each stage starts by agreeing on the outcome, writing down what must hold and planning how to verify it. The [stage template](.claude/skills/trace-what-matters/assets/stage.md) and [shared vocabulary](GLOSSARY.md) keep that definition consistent. Reuse your own tracker, evaluation platform and engineering tools. Other skills mentioned in the guides are optional.

## Boundaries

Use synthetic cases until data access and export are authorized. A missing audit leaves the result unknown. A promising comparison justifies further testing. Production changes, paid runs, recurring jobs and external actions each need appropriate permission.

Read the [design decisions](docs/adr/0001-evidence.md) or [contribution guide](CONTRIBUTING.md). Released under the [MIT License](LICENSE).
