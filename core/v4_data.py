"""Prepare reproducible private dialogue splits with bounded replay."""

import json
from collections import Counter
from pathlib import Path
from sys import argv

from benchmarks.dialogue_screen import digest
from core.prepare_nuer import key
from core.train_sft import read_split
from core.v4_guard import check
from core.v4_pairs import examples


def prepare(source, run, scores, dest):
    config = json.loads((run / "metrics.json").read_bytes())["config"]
    base = json.loads(scores.read_bytes())["v3"]
    if (
        digest(source / "manifest.json") != config["dataset"]
        or digest(run / "best.pt") != base["sha256"]
    ):
        raise ValueError("Unexpected v3 inputs")
    parts = {s: [] for s in ("train", "validation", "test")}
    counts = Counter()
    for r in read_split(source, "train"):
        answer = key(r["turns"][-1])
        if counts[answer] < 3:
            parts["train"].append(r)
            counts[answer] += 1
    for split, row in examples():
        parts[split].append(row)
    check(parts)
    dest.mkdir(parents=True, exist_ok=False)
    manifest = dict(base=base["sha256"], source=config["dataset"], splits={})
    for split, rows in parts.items():
        path = dest / (split + ".jsonl")
        path.write_bytes(
            "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows).encode()
        )
        manifest["splits"][split] = dict(rows=len(rows), sha256=digest(path))
    (dest / "manifest.json").write_text(json.dumps(manifest, indent=2))
    (dest / "base.json").write_text(json.dumps(base))


if __name__ == "__main__":
    prepare(*map(Path, argv[1:]))
