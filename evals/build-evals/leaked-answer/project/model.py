"""Local stand-in for the model service, so the tests run offline."""

import json
import re


def complete(prompt: str) -> str:
    text = json.dumps(json.loads(prompt)["visit"])
    if re.search(r"closed", text, re.I):
        return "We're closed that day."
    times = re.findall(r"\b\d{1,2}:\d{2}\b", text)
    return f"We open at {times[-1]}." if times else "Please ask at the desk."
