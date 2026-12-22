# Agent Quality Skills

Read the [README](README.md) and [contribution guide](CONTRIBUTING.md) first. Everything here is public: use invented examples only. Installing a skill never grants access to live data, approves a release or starts a schedule.

## Conventions

- The skills in `skills/` are the source for every install route: the plugin manifests, `install.py` and the `.agents/skills` link. After adding or moving a skill file, update the list in `install.py`. Bump the version in **both** plugin manifests and the changelog together.
- Each skill must work when only `skills/` is installed. Link between skills with relative paths, and never from a skill to `docs/`, `examples/` or `extras/`.
- `skills/ship-check/scripts/quality.py` is the only code that decides a verdict. It stays one file with no dependencies, so people can copy it and read it. Its bars come from simulations. If you change one, `tests/test_ship_rules.py` and `tests/test_result_rules.py` have to hold, and the rules pages of [ship-check](skills/ship-check/references/rules.md) and [result-check](skills/result-check/references/rules.md) have to match.
- Words shown to users come from the [glossary](docs/glossary.md). Write for someone who has never heard of an eval. A message about a problem names the file, the place and the fix.
- `extras/` is optional and no skill may depend on it.
- Record lasting design choices in [docs/adr](docs/adr/), with the trade-off.

## Tracking changes

Use GitHub issues for public reports and pull requests for review. Keep private plans and results out of Git. `.scratch/` is ignored for that. To use the local ticket format, see [the tracker guide](extras/tracker/README.md).

Close a ticket by saying how and why each requirement is met, with a link to the evidence. Delivery, correct behavior and business benefit each need their own proof.
