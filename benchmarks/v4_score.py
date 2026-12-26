"""Greedy generation with the model's own turn history."""

from collections import Counter
from unicodedata import normalize

from chat_sft import reply
from benchmarks.dialogue_run import converse
from sft_format import encode


def generate(model, tok, users):
    def respond(history):
        encode(tok, history, model.cfg.context - 48, prompt=True)
        return reply(model, tok, history)

    return converse(users, respond)


def score(records):
    counts = Counter()
    for row in records:
        turns = row["outputs"]
        answer = turns[-1]["text"] if len(turns) == len(row["users"]) else ""
        answer = normalize("NFC", answer.strip())
        counts["exact"] += int(
            bool(answer) and answer == normalize("NFC", row["target"])
        )
        counts["empty"] += int(not answer)
        counts["capped"] += int(any(t["capped"] for t in turns))
    return dict(n=len(records), **counts)
