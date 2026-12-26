"""Verify private inputs and reject prior material before model evaluation."""

from collections import Counter
import json
from pathlib import Path

from benchmarks.benchmark_screen import digest, read_cases
from core.corpus_guard import frozen, Guard
from core.prepare_nuer import key, shingles
from core.train_sft import read_split

CASES = Path(__file__).resolve().parents[1] / "benchmarks/v3/cases.jsonl"
LOCK = "8baabfa18148fcfa6c076e85f57f2d1e46241a3a96c2b25a4b2e4bcf6ac09886"


def cases():
    if digest(CASES) != LOCK:
        raise ValueError("Changed evaluation file")
    rows = [json.loads(line) for line in CASES.read_bytes().splitlines()]
    expected = {
        "everyday": 20,
        "passage": 20,
        "spelling": 20,
        "variation": 20,
        "followup": 20,
    }
    if (
        Counter(r["group"] for r in rows) != expected
        or len({r["id"] for r in rows}) != 100
    ):
        raise ValueError("Invalid balance or duplicate ID")
    turns = [key(u) for r in rows for u in r["users"]]
    if not all(turns) or len(set(turns)) != 140 or len(turns) != 140:
        raise ValueError("Expected 140 distinct nonempty user messages")
    return rows


def sources(base, expansion, dialogue, run):
    cfg = json.loads((run / "metrics.json").read_bytes())["config"]
    if digest(dialogue / "manifest.json") != cfg["dataset"]:
        raise ValueError("Unexpected dialogue manifest")
    if digest(base / "best.pt") != cfg["base"]:
        raise ValueError("Unexpected base checkpoint")
    manifest = expansion / "expansion.json"
    extra = expansion / "extra.jsonl"
    v2 = json.loads((base / "metrics.json").read_bytes())["config"]
    if (
        digest(manifest) != v2["expansion"]
        or digest(extra) != json.loads(manifest.read_bytes())["extra_sha256"]
    ):
        raise ValueError("Unexpected pretraining expansion")
    for name in ("train", "validation", "test"):
        for t in frozen(name):
            yield t
            if name != "train":
                yield " ".join(t.split()[:2])
        for row in read_split(dialogue, name):
            yield from row["turns"]
    for row in read_cases():
        yield row["prompt"]
        yield row["prompt"].removeprefix("A: ").removesuffix("\nB:")
    with extra.open(encoding="utf-8") as f:
        for line in f:
            yield json.loads(line)["text"]


def screen(rows, history):
    probes = [(r["id"], key(turn)) for r in rows for turn in r["users"]]
    index = Guard([], [p for _, p in probes])
    matches = set()
    for text in history:
        if index.reject(text) not in ("heldout", "near_heldout"):
            continue
        k = key(text)
        grams = shingles(k)
        spans = set(index.windows(k))
        for uid, p in probes:
            other = shingles(p)
            if (
                p == k
                or spans.intersection(index.windows(p))
                or (grams and other and len(grams & other) >= 0.85 * len(grams | other))
            ):
                matches.add(uid)
    if matches:
        raise ValueError(f"Prior overlap: {sorted(matches)}")
