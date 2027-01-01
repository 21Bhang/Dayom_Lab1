"""Validate an authored benchmark and check it against private model inputs."""

from collections import Counter
from itertools import chain
import json
from pathlib import Path

from core.corpus_guard import Guard, frozen
from core.prepare_expansion import digest
from core.prepare_nuer import key, shingles

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "benchmarks/v2/cases.jsonl"


def expansion_text(path):
    with path.open(encoding="utf8") as stream:
        for line in stream:
            yield json.loads(line)["text"]


def frozen_digest():
    expected = CASES.with_suffix(".sha256").read_text().split()[0]
    if digest(CASES) != expected:
        raise ValueError("Changed challenge set")
    return expected


def read_cases(path=CASES):
    rows = [json.loads(line) for line in path.read_bytes().splitlines()]
    groups = ("everyday", "passage", "spelling", "variation", "followup")
    if Counter(r["group"] for r in rows) != {k: 20 for k in groups}:
        raise ValueError("Expected five balanced categories")
    if (
        len({r["id"] for r in rows}) != 100
        or len({key(r["prompt"]) for r in rows}) != 100
    ):
        raise ValueError("Duplicate ID or normalized prompt")
    if Counter(r["pair"] for r in rows if r["group"] == "variation") != {
        str(i): 2 for i in range(1, 11)
    }:
        raise ValueError("Incomplete pairs")
    if Counter(r["group"] for r in rows if r["target"]) != dict(
        passage=16, spelling=20, followup=20
    ):
        raise ValueError("Unexpected target counts")
    return rows


def screen(rows, expansion, metrics):
    manifest = expansion / "expansion.json"
    extra = expansion / "extra.jsonl"
    config = json.loads(metrics.read_bytes())["config"]
    if (
        digest(manifest) != config["expansion"]
        or digest(extra) != json.loads(manifest.read_bytes())["extra_sha256"]
    ):
        raise ValueError("Wrong training expansion")
    if digest(ROOT / "data/nus/splits/manifest.json") != config["manifest"]:
        raise ValueError("Wrong course")
    old = frozen("validation") + frozen("test")
    corpus = chain(frozen("train"), old, expansion_text(extra))
    # Index the smaller prompt set. Trigram similarity is symmetric.
    prompts = [r["prompt"] for r in rows]
    guard = Guard([], prompts)
    prior = {key(" ".join(t.split()[:k])) for t in old for k in (1, 2)}
    matches = {r["id"] for r in rows if key(r["prompt"]) in prior}
    for text in corpus:
        if guard.reject(text) in ("heldout", "near_heldout"):
            k = key(text)
            a = shingles(k)
            for r in rows:
                p = key(r["prompt"])
                b = shingles(p)
                if (
                    p == k
                    or set(guard.windows(p)).intersection(guard.windows(k))
                    or (a and b and len(a & b) >= 0.85 * len(a | b))
                ):
                    matches.add(r["id"])
    if matches:
        raise ValueError(f"Overlap: {sorted(matches)}")
    return True
