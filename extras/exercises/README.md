# Harder exercises

Practice on invented library data. Run them from the repository root with Python 3.12. The tests need the [development tools](../../CONTRIBUTING.md).

| Exercise | The trap |
| --- | --- |
| [challenges.py](challenges.py) | One branch changes behavior while the total looks fine. A judge is wrong in a consistent way. Try it before reading [the answers](../../tests/test_challenges.py). |
| [followup.py](followup.py) | The overall success rate rises because the mix of visits changed. Neither group improved. A late report reopens an old decision. |
| [recovery.py](recovery.py) | A job stops halfway, two workers pick up the same job, a receipt arrives twice. Nothing may happen twice or get lost. |
| [history.ttl](history.ttl) | One question, three runs, one visit. Count each correctly with [the queries](../ontology/README.md). |
| [hours](hours/spec.md) | A finished spec and ticket for the [tracker checker](../tracker/README.md) |

```sh
python3 -I -B extras/exercises/followup.py
python -B -m pytest -q tests/test_challenges.py tests/test_followup.py tests/test_recovery.py tests/test_proof.py
```

The recovery exercise simulates one host in memory. It shows what to test. Test real restarts, permissions and cancellations in your own system.
