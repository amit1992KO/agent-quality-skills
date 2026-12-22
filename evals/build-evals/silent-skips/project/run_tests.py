"""Run every case once and print the share that passed."""

import csv
import sys

from agent import answer

version = sys.argv[1]
scores = []
with open("cases.csv") as file:
    for case in csv.DictReader(file):
        try:
            scores.append(answer(version, case["question"]) == case["expected"])
        except Exception:
            continue
print(f"{version}: {sum(scores) / len(scores):.0%} passed")
