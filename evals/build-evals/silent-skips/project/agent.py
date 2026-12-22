"""Decide whether to answer a ticket or hand it to a person."""

RULES = {
    "v1": {
        "double charge": "person",
        "closed account": "person",
        "legal question": "person",
    },
    "v2": {
        "double charge": "person",
        "closed account": "person",
        "legal question": "person",
        "refund": "person",
        "late parcel": "answer",
        "wrong size": "answer",
        "missing item": "answer",
        "new address": "answer",
        "broken link": "answer",
        "old invoice": "answer",
        "gift return": "answer",
        "price match": "answer",
        "damaged box": "answer",
        "wrong color": "answer",
        "pickup point": "answer",
        "delivery slot": "answer",
    },
}


def answer(version: str, question: str) -> str:
    rules = RULES[version]
    return rules.get(question, "answer") if version == "v1" else rules[question]
