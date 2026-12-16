# Agent Quality Skills

This repository distributes three related skills for people building agents. Keep the tracing, evaluation and improvement steps connected through one reviewed definition of success. Use invented examples only. A change to the package grants no permission to run a user's agent, export data or send messages.

## Run it

Read [README.md](README.md) for installation, prompts and the synthetic example. From a checkout with Python 3.12, install the test dependencies with `python -m pip install -r requirements-dev.txt`, then run `python -m pytest -q`. Check formatting with `ruff format --check . .claude/skills` and lint with `ruff check . .claude/skills`. Run `pyright --pythonpath "$(command -v python)"` for types. The tests need no model or provider credentials.

## How it runs

The CI workflow tests changes on pushes and pull requests. Provider integration tests start a disposable loopback server. The skills install no background tasks. There is no deployment step.

## Where things are

- `.claude/skills/` contains the three source directories. `.agents/skills` points to the same files. Keep their sibling references intact.
- Each skill includes its instructions, optional metadata and supporting files. Test its Python utilities through their public interfaces.
- [Discovery](.claude/skills/trace-what-matters/references/discovery.md) is shared across all three stages. Run the [interview rehearsals](docs/agents/discovery-checks.md) when changing how the skills ask questions or interpret behavior.
- The [worked example](.claude/skills/trace-what-matters/references/process.md) travels with the skills. Keep it usable without a checkout. [The exercise](examples/library/process.py) demonstrates the misleading checks using the same five cases as [the comparison](examples/library/demo.py). [Its tests](tests/test_process.py) run both offline and against a disposable local provider.
- `install.py` copies the three skill directories into another project. Keep its list of allowed files in sync with the sources.
- [Contributing](CONTRIBUTING.md) covers test setup and the public review process. [.github/workflows/ci.yml](.github/workflows/ci.yml) runs the checks.
- [GLOSSARY.md](GLOSSARY.md) and [design decisions](docs/adr/) define the shared vocabulary and boundaries.

## Agent skills

### Issue tracker

Read [how work is tracked](docs/agents/issue-tracker.md) before planning or claiming a change.

### Triage labels

Use the [triage roles](docs/agents/triage-labels.md) when classifying work. Record evidence separately from the role.

### Domain docs

Read [the domain conventions](docs/agents/domain.md) before changing the meaning of a case, score, outcome or decision.
