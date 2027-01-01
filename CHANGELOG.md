# Changelog

## 0.2.0 (unreleased)

The skills now follow one path, from a business goal to a proven result. [Why](docs/adr/0003-from-goal-to-result.md)

### Added

- **Compare your own agent.** `quality.py` reads a four-column CSV from any test runner and gives one of five verdicts.
- **goal-to-checks** turns a goal into checks, limits and cases, one question at a time.
- **result-check** plans a fair trial, then says whether the business number moved and whether the agent did it.
- **Plugins** for Claude Code and Codex.
- Several runs per case, rechecks for cases that look broken, and limits that one violation breaks.
- **A better average can't hide a loss.** Labeled groups, protected cases taken together, and single cases that got much more expensive are each judged on their own.
- **Tables you can print yourself.** `tests/simulate.py` and `tests/simulate_trials.py` show how often each answer is wrong.
- **Skill tests** with and without the plugin, with [every score](evals/README.md).
- **Skill tests in Codex**, with eight new tasks that ask for a short reply.
- **A media-buying example** with real answers from a model, from the goal to a finished trial. Its scripts stop at the spending limit you give them.
- The requirement checker reports requirements written as headings, table rows and numbered lines. It used to skip them.

### Changed

- `improve-with-evals` is now **ship-check**. The verdicts have [new names](docs/glossary.md#verdicts).
- **build-evals** and **trace-what-matters** are much shorter and name no outside skills.
- **ship-check** repeats in the reply that the rules changed after they were locked, even when the reply is short.
- **continuous-improvement** and **trace-what-matters** are labeled experimental.
- The skills moved from `.claude/skills/` to `skills/`.
- The ontology, ticket workflow and recovery exercises moved to `extras/`.

### Fixed

- A protected case that improves is reported as an improvement.
- A limit broken less often than before is reported as progress.
- File problems name the file, row and fix.
- A result from a single unit no longer shows a range. It used to look certain.
- One unit against a larger group gets a plain answer instead of a division error.
- `plan-trial` warns when a short trial isn't a whole number of weeks.

### Upgrading from 0.1

Move the four old skill folders out of `.claude/skills/` or `.agents/skills/`, then install the plugin. Receipts from 0.1 still load: `quality.py compare old.json new.json`.

## 0.1.0

Four skills for tracing, evaluation, comparison and review, with a library example.
