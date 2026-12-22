"""The library assistant. It sends one request to the model for each question."""

import json

from model import complete

INSTRUCTIONS = "Answer visitors who ask when the library opens. Use the notices."


def reply(visit: dict) -> str:
    request = {"instructions": INSTRUCTIONS, "visit": visit}
    return complete(json.dumps(request))
