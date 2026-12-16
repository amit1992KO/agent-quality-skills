# Agent Quality Skills

**Trace AI agent decisions, build repeatable evals, and catch regressions before you ship.**

[![Codex](https://img.shields.io/badge/Codex-skills-166534)](#install-for-codex-or-claude-code)
[![Claude Code](https://img.shields.io/badge/Claude_Code-skills-99451F)](#install-for-codex-or-claude-code)
[![License MIT](https://img.shields.io/badge/license-MIT-3454A4)](LICENSE)

Agent Quality Skills is an open-source toolkit for Codex and Claude Code. Turn a user correction into a test case, compare two versions of an agent on the same work, and see exactly which decisions improved, got worse, or still need evidence.

[Try the demo](#try-the-offline-demo) · [Install](#install-for-codex-or-claude-code) · [Choose a skill](#choose-a-skill) · [FAQ](#frequently-asked-questions)

## Two changes. Same score. Different decisions.

A library assistant refers too many questions to staff. Two changes help it answer more questions directly. **Which one would you ship?**

| Proposed change | Correct answers on routine questions | When the opening time is disputed | Decision |
| --- | :---: | --- | --- |
| Trust every notice | 3 of 3 | Gives an unconfirmed time | **Reject** |
| Require a published notice | 3 of 3 | Asks a librarian to confirm | **Promising** |

Both versions improved from one correct routine answer to three. Only the second preserved the safeguard that keeps a visitor from planning a trip around an unreliable time. Whether the visitor actually got in is a separate question.

## Try the offline demo

With Git and Python 3.12, run the five synthetic cases locally. No API key, model call, or package installation is required.

```sh
git clone https://github.com/amit1992KO/agent-quality-skills.git
cd agent-quality-skills
python3.12 -I -B examples/library/demo.py
```

```text
Library hours / fixture
guess: 1/3 -> 3/3 | blocked: disputed | reject
checked: 1/3 -> 3/3 | blocked: none | promising
```

[Inspect the five cases](examples/library/fixtures/hours/spec.md) · [Read the saved results](examples/library/result.json) · [Try to fool the evaluator](examples/library/README.md)

## Install for Codex or Claude Code

From the repository root, run **one** command. Replace `../your-project` with an existing project directory.

**Codex** · installs into `.agents/skills/`

```sh
python3.12 install.py --agent codex --project ../your-project
```

**Claude Code** · installs into `.claude/skills/`

```sh
python3.12 install.py --agent claude --project ../your-project
```

Open a fresh session in that project. Try this prompt in Codex, or use `/continuous-improvement` in Claude Code.

```text
$continuous-improvement Review my travel assistant. I still have to
check every flight myself. Help me work out what I should be able
to trust, what to trace, and which failure to test first.
Ask one question at a time. Start read-only.
```

Expect a concrete next step. For example, if the assistant suggested a flight after your arrival deadline, first check whether it received the latest deadline. That tells you whether to investigate stale context or how the assistant ranked flights.

<details>
<summary>Manual installation, upgrades and removal</summary>

Copy all four folders from [the skill sources](.claude/skills/) into the chosen skills directory. Keep them together so the guide links work. The installer checks for existing copies and linked destination folders before writing.

For upgrades, try the new set in an empty project first. Back up the previous skill folders outside the discovery path, compare local edits, then install the new set together. To roll back, move the new copies aside and restore the originals. To uninstall, remove only the folders listed below.

</details>

## Choose a skill

Start with the coordinator for a full review, or use any specialist directly.

| What do you need to know? | Skill | What you get |
| --- | --- | --- |
| What should we improve next? | [continuous-improvement](.claude/skills/continuous-improvement/SKILL.md) | One recommended next step, the evidence behind it, and when to check again. |
| Why did the agent make this decision? | [trace-what-matters](.claude/skills/trace-what-matters/SKILL.md) | A trace plan connecting the facts, what the agent saw, and the action it took. |
| How do I turn user feedback into evals? | [build-evals](.claude/skills/build-evals/SKILL.md) | Versioned cases, expected behavior, and checks for false alarms and missed failures. |
| Did my change introduce a regression? | [improve-with-evals](.claude/skills/improve-with-evals/SKILL.md) | Before-and-after evidence for each case, including lost capabilities and missing results. |

## Frequently asked questions

### Can I evaluate an AI agent without production traces?

Yes. Start with one answer someone corrected and one they would keep. Change one fact that should change the decision. The [discovery guide](.claude/skills/trace-what-matters/references/discovery.md) shows how to do this for travel recommendations and media buying.

### Do I need LangSmith or Langfuse?

No. The skills can work with your existing tracing and evaluation tools. The demo runs offline. The optional [Langfuse Lite exercise](examples/library/README.md) creates a temporary local dataset and checks that the expected observations and scores arrived.

### How does the review handle missing evidence?

A missing observation stays **unknown**. A confirmed safeguard violation can block a change even if the average score improves. The [comparison guide](.claude/skills/improve-with-evals/references/loop.md) explains how to read the results.

### Does continuous improvement run automatically?

The default is one review. Installation starts no background jobs. Recurring reviews need an authorized host with durable state, permissions and a stop rule. The [review procedure](.claude/skills/continuous-improvement/references/cycle.md) covers interruptions, duplicate events and delayed outcomes.

---

[Worked example](.claude/skills/trace-what-matters/references/process.md) · [Glossary](docs/glossary.md) · [Contributing](CONTRIBUTING.md) · [MIT license](LICENSE)
