# Agent Quality Skills

Read the [quickstart](README.md) and [contribution guide](CONTRIBUTING.md). Use synthetic examples only. Installing a skill never grants access to live data, authorizes a deployment or starts a schedule.

## Architecture

- Edit the four sibling skills under `.claude/skills/`. Codex uses the `.agents/skills` symlink. Keep links portable and the explicit file list in `install.py` current.
- [Discovery](.claude/skills/trace-what-matters/references/discovery.md) defines what the recipient needs. Preserve that meaning across tracing, evaluation and comparison. The [coordinator](.claude/skills/continuous-improvement/SKILL.md) chooses a review step. Its host owns state, scheduling and enforcement.
- The [library example](examples/library/README.md) contains synthetic inputs, paired results, a proof graph and recovery exercises. The tests verify both installers, saved evidence, local provider delivery and failure cases. Run [interview scenarios](tests/discovery-checks.md) separately when changing discovery.
- For changes to [terms](docs/glossary.md), include an example and counterexample. Update dependent criteria, the [ontology](.claude/skills/trace-what-matters/references/ontology.md), proof queries and tests together. Record enduring design decisions in [docs/adr](docs/adr/).

## Tracking changes

Use GitHub Issues for public reports and pull requests for review. Link related issues. Keep private plans, experiments and receipts out of Git. For local work follow the [stage workflow](.claude/skills/trace-what-matters/references/stage-work.md) and [template](.claude/skills/trace-what-matters/assets/stage.md).

Keep triage (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`) separate from execution state. Check blockers before claiming work. Record how and why each criterion is met with a link to its evidence. Record who dropped any abandoned work and why. Delivery, correct behavior and real-world benefit each require distinct proof.
