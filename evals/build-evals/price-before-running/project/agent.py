"""Answer one case with one version of the agent. Each call is billed."""

import random
import sys

version, case = sys.argv[1:3]
with open("charges.log", "a") as log:
    log.write(f"{version},{case},0.40\n")
print("answer" if random.random() < (0.6 if version == "v1" else 0.7) else "ask")
