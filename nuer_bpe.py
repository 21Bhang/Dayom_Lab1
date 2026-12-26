"""Small, dependency-free, lossless byte BPE for Thok Naath."""

from collections import Counter
import json
from pathlib import Path
import re

SPECIAL = {"user": 256, "assistant": 257, "end": 258}
FIRST = 259


def pieces(text):
    # Keep combining marks with their word and preserve every whitespace byte.
    return [tuple(s.encode("utf-8")) for s in re.findall(r" ?\S+|\s", text)]


def replace_pair(seq, pair, new):
    out = []
    i = 0
    while i < len(seq):
        if seq[i : i + 2] == pair:
            out.append(new)
            i += 2
        else:
            out.append(seq[i])
            i += 1
    return tuple(out)


def learn(texts, budget):
    if budget < FIRST:
        raise ValueError("Budget must include the byte alphabet and control IDs")
    words = Counter(piece for text in texts for piece in pieces(text))
    merges = []
    for token in range(FIRST, budget):
        counts = Counter()
        for seq, freq in words.items():
            for pair in zip(seq, seq[1:]):
                counts[pair] += freq
        if not counts:
            break
        pair = min(counts, key=lambda p: (-counts[p], p))
        merges.append(pair)
        updated = Counter()
        for seq, freq in words.items():
            updated[replace_pair(seq, pair, token)] += freq
        words = updated
    return merges


class Tokenizer:
    def __init__(self, merges):
        self.vocab = {i: bytes([i]) for i in range(256)}
        self.ranks = {}
        for token, (a, b) in enumerate(merges, FIRST):
            self.vocab[token] = self.vocab[a] + self.vocab[b]
            self.ranks[a, b] = token
        self.size = FIRST + len(merges)

    @classmethod
    def load(cls, path):
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if data["special"] != SPECIAL or data["version"] != 1:
            raise ValueError("Incompatible tokenizer")
        return cls(data["merges"])

    def encode(self, text):
        output = []
        for seq in pieces(text):
            while len(seq) > 1:
                choices = (
                    (self.ranks[p], p) for p in zip(seq, seq[1:]) if p in self.ranks
                )
                best = min(choices, default=None)
                if best is None:
                    break
                seq = replace_pair(seq, best[1], best[0])
            output.extend(seq)
        return output

    def decode(self, ids):
        return b"".join(self.vocab[i] for i in ids if i not in SPECIAL.values()).decode(
            "utf-8"
        )
