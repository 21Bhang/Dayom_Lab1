"""Read-only checks against the recorded pretraining run."""

from hashlib import sha256
import json
from pathlib import Path

from gpt_io import DATA, BPE, load_weights
from core.prepare_nuer import key
from nuer_bpe import SPECIAL

REPORT = DATA.parents[1] / "experiments/v1-train.json"


def checked(path, digest):
    data = Path(path).read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Checksum mismatch: {path}")
    return data


def verify(weights):
    run = json.loads(REPORT.read_bytes())
    config = run["runs"][run["selected_run"] - 1]["config"]
    checked(weights, run["sha256"])
    checked(BPE, config["tokenizer"])
    root = DATA / "splits"
    manifest = json.loads(checked(root / "manifest.json", config["manifest"]))
    seen_ids, seen_text, seen_topics = set(), set(), set()
    splits = {}
    for name in ("train", "validation", "test"):
        spec = manifest["files"][name]
        raw = checked(root / (name + ".jsonl"), spec["sha256"])
        rows = [json.loads(line) for line in raw.splitlines()]
        ids = {r["id"] for r in rows}
        texts = {key(r["text"]) for r in rows}
        topics = {r["topic"] for r in rows}
        if (
            len(rows) != spec["rows"]
            or len(ids) != len(rows)
            or len(texts) != len(rows)
            or seen_ids & ids
            or seen_text & texts
            or seen_topics & topics
        ):
            raise ValueError(f"Invalid partition: {name}")
        seen_ids.update(ids)
        seen_text.update(texts)
        seen_topics.update(topics)
        splits[name] = rows
    model, tokenizer = load_weights(weights)
    return model, tokenizer, splits, run["sha256"], manifest["files"]["test"]["sha256"]


def encode_rows(rows, tokenizer, context):
    sequences = []
    for row in rows:
        ids = tokenizer.encode(row["text"])
        if not ids or len(ids) + 1 > context or tokenizer.decode(ids) != row["text"]:
            raise ValueError(row["id"])
        sequences.append([SPECIAL["end"], *ids, SPECIAL["end"]])
    return sequences
