"""Measure normalized phrase exposure in earlier pretraining text."""

import json
from core.prepare_nuer import key


def exposure(test, path):
    with path.open(encoding="utf8") as stream:
        text = "\n".join(" " + key(json.loads(line)["text"]) + " " for line in stream)
    return {r["source"]: [" " + key(t) + " " in text for t in r["turns"]] for r in test}
