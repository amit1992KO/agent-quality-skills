"""Select a review step from established findings. No data access or actions."""

import argparse

# Precedence selects the next step. Keep every finding in the work record.
ROUTES = {
    "harm": "contain",
    "blocked": "stop",
    "intent": "goal-to-checks",
    "coverage": "trace-what-matters",
    "judge": "build-evals",
    "unknown": "investigate",
    "audit": "audit",
    "lesson": "memory",
    "outcome": "result-check",
    "pending": "wait",
    "experiment": "ship-check",
    "unchanged": "quiet",
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("findings", nargs="+", choices=tuple(ROUTES))
    flags = set(parser.parse_args().findings)
    if "unchanged" in flags and len(flags) != 1:
        parser.error("unchanged must stand alone")
    print(next(step for flag, step in ROUTES.items() if flag in flags))


if __name__ == "__main__":
    main()
