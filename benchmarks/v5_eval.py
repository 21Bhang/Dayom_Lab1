"""Compare free-running source replies and retained skills."""

import json
from sys import argv
from pathlib import Path
import torch

from benchmarks.completion_checks import check
from benchmarks.dialogue_metrics import summarize
from benchmarks.dialogue_screen import digest, cases
from benchmarks.evaluate_sft import measure
from gpt_io import load_weights
from core.prepare_nuer import key
from core.train_sft import read_split
from benchmarks.v4_score import generate, score
from benchmarks.v5_exposure import exposure


def final(row):
    return (
        row["outputs"][-1]["text"] if len(row["outputs"]) == len(row["users"]) else ""
    )


def compare(parent, run, data, drills, expansion, out):
    state = json.loads((run / "metrics.json").read_bytes())
    cfg = state["config"]
    if (
        digest(parent / "best.pt") != cfg["base"]
        or digest(data / "manifest.json") != cfg["dataset"]
        or digest(drills / "manifest.json")
        != json.loads((parent / "metrics.json").read_bytes())["config"]["dataset"]
    ):
        raise ValueError("Wrong model or data")
    if state["epoch"] < cfg["epochs"] and state["stale"] < cfg["patience"]:
        raise ValueError("Incomplete training")
    torch.set_num_threads(2)
    test = read_split(data, "test")
    known = {key(t) for r in read_split(data, "train") for t in r["turns"][1::2]}
    out.mkdir(parents=True, exist_ok=False)
    result = {"exposure": exposure(test, expansion)}
    for name, folder in (("v4", parent), ("v5", run)):
        weights = folder / "best.pt"
        model, tok = load_weights(weights)
        metrics, _ = measure(weights, test, known)
        records = []
        for item in test + read_split(drills, "test"):
            users = item["turns"][::2]
            row = dict(
                users=users,
                target=item["turns"][-1],
                outputs=generate(model, tok, users),
                kind=item["kind"],
                source=item.get("source", item["group"]),
            )
            row.update(check("", final(row), row["target"], known))
            records.append(row)
        groups = {}
        for k in ("quoted", "scene"):
            subset = [r for r in records if r["kind"] == k]
            groups[k] = dict(
                score(subset),
                word_f1=sum(r["word_f1"] for r in subset) / len(subset),
                distinct=len({final(r) for r in subset} - {""}),
            )
        previous = cases()
        for r in previous:
            r["replies"] = generate(model, tok, r["users"])
        result[name] = dict(
            sha256=digest(weights),
            teacher_loss=metrics["loss"],
            source=groups,
            drills=score(records[len(test) :]),
            previous=summarize(previous, known),
        )
        (out / (name + ".json")).write_text(
            json.dumps(dict(records=records, previous=previous), ensure_ascii=False),
            encoding="utf8",
        )
    (out / "scores.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf8"
    )


if __name__ == "__main__":
    compare(*map(Path, argv[1:]))
