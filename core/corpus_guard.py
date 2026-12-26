"""Conservative filters against the frozen course partitions."""

from collections import defaultdict
from hashlib import sha256
import json

from core.prepare_nuer import OUT, key, shingles


def frozen(name):
    expected = json.loads((OUT / "manifest.json").read_bytes())["files"][name]
    data = (OUT / (name + ".jsonl")).read_bytes()
    if sha256(data).hexdigest() != expected["sha256"]:
        raise ValueError("Changed course split")
    return [json.loads(line)["text"] for line in data.splitlines()]


class Guard:
    def __init__(self, train, heldout):
        self.seen = {key(t) for t in train}
        self.locked = {key(t) for t in heldout}
        self.grams = [shingles(k) for k in sorted(self.locked)]
        self.index = defaultdict(list)
        self.spans = set()
        for i, grams in enumerate(self.grams):
            for part in grams:
                self.index[part].append(i)
        for text in self.locked:
            self.spans.update(self.windows(text))

    @staticmethod
    def windows(text):
        words = text.split()
        return (tuple(words[i : i + 5]) for i in range(len(words) - 4))

    def reject(self, text):
        k = key(text)
        if not k:
            return "empty"
        if k in self.locked or any(w in self.spans for w in self.windows(k)):
            return "heldout"
        if k in self.seen:
            return "duplicate"
        grams = shingles(k)
        for i in {i for g in grams for i in self.index[g]}:
            other = self.grams[i]
            if min(len(grams), len(other)) >= 0.85 * max(len(grams), len(other)):
                if len(grams & other) >= 0.85 * len(grams | other):
                    return "near_heldout"
        return None

    def add(self, text):
        self.seen.add(key(text))
