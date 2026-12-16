# Contributing

Start with the [library example](examples/library/README.md). For a bug report, open a GitHub issue with a minimal invented case, the expected result and what you saw. Use synthetic data in patches, screenshots and issues. Leave out trace exports, credentials, real conversations and local project details.

## Run the checks

Use Python 3.12 and a recent Node.js installation for Pyright. From the repository root on macOS or Linux, run the following.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-dev.txt
ruff format --check . .claude/skills
ruff check . .claude/skills
pyright --pythonpath "$(command -v python)"
python -B -m pytest -q
```

The suite tests installation into a separate project, validates the example and its evidence, checks incomplete and misleading comparisons, and runs a local Langfuse Lite experiment. No model calls or hosted accounts are required. For the isolated unit tests, use `python -B -m pytest -q -m unit`. Run the complete suite before submitting.

## Make a change

1. Describe a user-visible outcome and one counterexample. Write a failing test before changing behavior.
2. Edit the canonical sources under `.claude/skills/`. Keep the four folders portable. If you add or move a file, update the list in `install.py` and check the sibling links.
3. Update the relevant guide alongside code. When semantics change, update the [glossary](docs/glossary.md), the affected rubric version and the tests. Review evidence changes against the original criterion before updating any digests.
4. Run the commands above. Open a pull request against `dev` and describe the change, the criterion it satisfies, the checks run and any limitations. Link the related issue if there is one.

For changes to the interview, run the [manual scenarios](tests/discovery-checks.md). The [design record](docs/adr/0002-continuous-review.md) explains the boundaries. Please keep other skill packs optional and reference their original authors. Only contribute work you can share under the [MIT License](LICENSE).
