# Contributing

For a bug, open an issue with a small invented case, what you expected and what you saw. Leave out real conversations, trace exports, credentials and project details.

## Run the checks

You need Python 3.12 and a recent Node.js for Pyright. On macOS or Linux, from the repository root:

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-dev.txt
ruff format --check .
ruff check .
pyright --pythonpath "$(command -v python)"
python -B -m pytest -q
```

The suite makes no model calls and needs no account. It covers the verdicts, simulated error rates, installation into another project, the example and a temporary local Langfuse server. While working, `python -B -m pytest -q -m unit` is faster.

## Make a change

1. Describe what a user will notice, and one case where the new behavior would be wrong. Write the failing test first.
2. Change the skill under `skills/`, and its guide in the same pull request. `AGENTS.md` lists the conventions.
3. Run the checks above. Open a pull request against `dev` with what changed, how you tested it and what it doesn't cover.

If you change how a skill **talks to people**, automated tests won't show the effect. Run the [interview rehearsals](tests/interviews.md) in a fresh session. To measure a skill with and without the plugin, see [the plugin tests](evals/README.md). Those use your own model account and cost money.

Reference the authors of other work you build on. Contribute only what you may share under the [MIT license](LICENSE).
