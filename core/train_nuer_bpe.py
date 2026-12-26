"""Fit once on training text and compare nested vocabularies on validation."""

from hashlib import sha256
import json
from statistics import median
from math import ceil

from core.prepare_nuer import OUT, ROOT
from nuer_bpe import FIRST, SPECIAL, Tokenizer, learn

MODEL = ROOT / "tokenizer.json"


def read_split(name):
    data = (OUT / (name + ".jsonl")).read_bytes()
    return data, [json.loads(line) for line in data.splitlines()]


def evaluate(model, rows):
    lengths = []
    overflow = []
    total = 0
    for row in rows:
        text = row["text"]
        ids = model.encode(text)
        if model.decode(ids) != text:
            raise ValueError(row["id"])
        total += len(ids)
        lengths.extend(len(model.encode(word)) for word in text.split())
        if len(model.encode(row["english"])) + len(ids) + 3 > 257:
            overflow.append(row["id"])
    return dict(
        size=model.size,
        median=median(lengths),
        p95=sorted(lengths)[ceil(0.95 * len(lengths)) - 1],
        tokens=total,
        overflow=overflow,
    )


def train():
    raw, rows = read_split("train")
    valid, validation = read_split("validation")
    merges = learn((r["text"] for r in rows), 4096)
    scores = {}
    for budget in (2048, 4096):
        candidate = Tokenizer(merges[: budget - FIRST])
        scores[str(budget)] = evaluate(candidate, validation)

    def score(b):
        s = scores[b]
        return len(s["overflow"]), s["tokens"], s["size"]

    best = min(scores, key=score)
    return dict(
        version=1,
        special=SPECIAL,
        train_sha256=sha256(raw).hexdigest(),
        validation_sha256=sha256(valid).hexdigest(),
        validation=scores,
        chosen_budget=int(best),
        merges=merges[: int(best) - FIRST],
    )


if __name__ == "__main__":
    result = train()
    MODEL.write_bytes((json.dumps(result) + "\n").encode())
    print(result["validation"], result["chosen_budget"])
