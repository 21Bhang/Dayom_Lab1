"""Run matched drills and regression checks without updating either model."""

import json
from pathlib import Path
from sys import argv

import torch

from benchmarks.dialogue_metrics import summarize
from benchmarks.dialogue_screen import cases, digest
from benchmarks.evaluate_sft import measure
from gpt_io import load_weights
from core.prepare_nuer import key
from core.train_sft import read_split
from benchmarks.v4_score import generate, score
from benchmarks.v4_shift import shift


def standard(row):
    """Supply only user prompts. Generation fills in every assistant turn."""
    return row["turns"][::2]


def compare(v3, v4, data, original, out):
    torch.set_num_threads(2)
    state = json.loads((v4 / "metrics.json").read_bytes())
    cfg = state["config"]
    meta = json.loads((data / "manifest.json").read_bytes())
    if (
        digest(v3 / "best.pt") != cfg["base"]
        or cfg["base"] != meta["base"]
        or digest(data / "manifest.json") != cfg["dataset"]
        or digest(original / "manifest.json") != meta["source"]
    ):
        raise ValueError("Unmatched inputs")
    if state["epoch"] < cfg["epochs"] and state["stale"] < cfg["patience"]:
        raise ValueError("Finish training before testing")
    test = read_split(data, "test")
    known = {key(t) for r in read_split(original, "train") for t in r["turns"][1::2]}
    out.mkdir(parents=True, exist_ok=False)
    results = {}
    for name, folder in (("v3", v3), ("v4", v4)):
        weights = folder / "best.pt"
        model, tok = load_weights(weights)
        records = []
        stats = {}
        for frame, prompts in (
            ("standard", standard),
            ("shift", shift),
        ):
            for row in test:
                users = prompts(row)
                records.append(
                    dict(
                        frame=frame,
                        kind=row["kind"],
                        users=users,
                        target=row["turns"][-1],
                        outputs=generate(model, tok, users),
                    )
                )
            stats[frame] = {
                k: score([r for r in records if r["frame"] == frame and r["kind"] == k])
                for k in sorted({r["kind"] for r in test})
            }
        old = cases()
        for row in old:
            row["replies"] = generate(model, tok, row["users"])
        retention, answers = measure(weights, read_split(original, "test"), known)
        results[name] = dict(
            drills=stats, previous=summarize(old, known), retention=retention
        )
        payload = dict(drills=records, previous=old, retention=answers)
        (out / (name + ".json")).write_text(
            json.dumps(payload, ensure_ascii=False), encoding="utf8"
        )
        (out / "scores.json").write_text(
            json.dumps(results, indent=2, ensure_ascii=False), encoding="utf8"
        )


if __name__ == "__main__":
    compare(*map(Path, argv[1:]))
