"""Build private, grouped dialogue partitions without modifying v2 inputs."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from benchmarks.benchmark_screen import read_cases
from core.corpus_guard import Guard, frozen
from nuer_bpe import Tokenizer
from core.prepare_nuer import ROOT, key
from sft_format import encode
from core.sft_sources import read_pairs, quoted, phrasebook
from core.sft_tasks import followups, spelling, practice


def partition(group):
    # Entire English prompt families stay together.
    if group.startswith("intent:"):
        if group in {
            "intent:how are the cattle doing",
            "intent:how are you feeling today",
        }:
            return "validation"
        if group in {"intent:is your family well", "intent:how are you this morning"}:
            return "test"
        return "train"
    if group.startswith("word:"):
        return {"0": "test", "1": "validation"}.get(
            sha256(group.encode()).hexdigest()[0], "train"
        )
    return "train"


def prepare(stories, phrase_path, out):
    story, book = read_pairs(stories), read_pairs(phrase_path)
    tok = Tokenizer.load(ROOT / "tokenizer.json")
    prior = frozen("validation") + frozen("test")
    for item in read_cases():
        prior.extend(
            [item["prompt"], item["prompt"].removeprefix("A: ").removesuffix("\nB:")]
        )
    guard = Guard([], prior)
    rows = {s: [] for s in ("train", "validation", "test")}
    skipped, owners, used = Counter(), {}, set()
    prompts = set()

    def accept(r):
        turns = r["turns"]
        sig = tuple(key(t) for t in turns)
        name = partition(r["group"])
        if not all(sig) or any(guard.reject(t) for t in turns):
            skipped["blocked_or_empty"] += 1
            return False
        if any(owners.get(q, name) != name for q in sig[::2]):
            skipped["cross_split_user"] += 1
            return False
        if sig in used or sig[:-1] in prompts:
            skipped["duplicate_context"] += 1
            return False
        if sum(len(tok.encode(t)) + 2 for t in turns) > 257:
            skipped["oversize"] += 1
            return False
        encode(tok, turns, 256)
        prompts.add(sig[:-1])
        used.add(sig)
        for q in sig[::2]:
            owners[q] = name
        rows[name].append(r)
        return True

    pairs = list(quoted(story)) + list(phrasebook(book))
    pairs.sort(key=lambda r: partition(r["group"]) == "train")
    for row in pairs:
        if accept(row) and row["kind"] == "quoted":
            index = {"train": 1966, "validation": 1967, "test": 1964}[
                partition(row["group"])
            ]
            for task in followups(row, book, index):
                accept(task)
    for row in practice(book):
        accept(row)
    for row in spelling(book + story):
        accept(row)
    if not all(rows.values()):
        raise ValueError("Missing split")
    out.mkdir(parents=True, exist_ok=False)
    report = dict(
        exclusions=dict(skipped),
        sources=[sha256(p.read_bytes()).hexdigest() for p in (stories, phrase_path)],
        splits={},
    )
    for name, data in rows.items():
        raw = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in data).encode()
        (out / (name + ".jsonl")).write_bytes(raw)
        report["splits"][name] = dict(
            rows=len(data),
            kinds=dict(Counter(r["kind"] for r in data)),
            sha256=sha256(raw).hexdigest(),
        )
    (out / "manifest.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("stories", "phrase_path", "out"):
        p.add_argument(name, type=Path)
    print(prepare(**vars(p.parse_args())))
