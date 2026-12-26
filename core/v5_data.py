"""Bind private dialogue partitions to the selected v4 weights."""

import json
from pathlib import Path
from sys import argv
from collections import Counter

from benchmarks.dialogue_screen import digest
from core.v5_sources import collect
from core.v5_guard import audit


def prepare(stories, book, original, data, run, scores, out):
    parent = json.loads(scores.read_bytes())["v4"]["retention"]["sha256"]
    cfg = json.loads((run / "metrics.json").read_bytes())["config"]
    if (
        digest(run / "best.pt") != parent
        or digest(data / "manifest.json") != cfg["dataset"]
        or digest(original / "manifest.json")
        != json.loads((data / "manifest.json").read_bytes())["source"]
    ):
        raise ValueError("Inconsistent v4 inputs")
    parts = collect(stories, book, original)
    audit(parts, data)
    out.mkdir(parents=True, exist_ok=False)
    meta = dict(sha256=parent, sources=[digest(stories), digest(book)], splits={})
    for name, rows in parts.items():
        path = out / (name + ".jsonl")
        path.write_bytes(
            "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows).encode()
        )
        meta["splits"][name] = dict(
            rows=len(rows), sha256=digest(path), kinds=Counter(r["kind"] for r in rows)
        )
    (out / "manifest.json").write_text(json.dumps(meta, indent=2))


if __name__ == "__main__":
    prepare(*map(Path, argv[1:]))
