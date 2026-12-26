"""Compare versioned inference files on identical frozen validation inputs."""

import argparse
import json
from pathlib import Path

import torch

from benchmarks.evaluate_nuer import completions
from gpt_io import load_weights, DATA, BPE
from benchmarks.heldout_scores import score
from core.prepare_expansion import digest
from core.prepare_nuer import key
from benchmarks.review_nuer import unique
from core.train_data import corpus

EXP = DATA.parents[1] / "experiments"


def metrics(weights, expected, recorded, training):
    if digest(weights) != expected:
        raise ValueError("Wrong inference checkpoint")
    cfg = recorded["config"]
    if cfg["tokenizer"] != digest(BPE) or cfg["manifest"] != digest(
        DATA / "splits/manifest.json"
    ):
        raise ValueError("Incompatible validation inputs")
    model, tok = load_weights(weights)
    sequences = corpus(tok, "validation", model.cfg.context)
    result = score(model, sequences)
    if abs(result["loss"] - recorded["best"]["validation"]) > 1e-5:
        raise ValueError("Could not reproduce selected validation loss")
    rows = [
        json.loads(s)
        for s in (DATA / "splits/validation.jsonl").read_bytes().splitlines()
    ]
    records, flags = completions(model, tok, rows, training)
    distinct = unique(records)
    result["bigram_loss"] = recorded["bigram"]
    result["completion_rows"] = flags
    result["distinct_prompts"] = {
        k: sum(r[k] for r in distinct)
        for k in ("empty", "capped", "repeated_trigram", "replacement", "train_match")
    }
    return result


def compare(v1, v2, expansion, report):
    torch.set_num_threads(2)
    old = json.loads((EXP / "nuer-v1/results.json").read_bytes())
    new = json.loads(report.read_bytes())
    base = {
        key(json.loads(s)["text"])
        for s in (DATA / "splits/train.jsonl").read_bytes().splitlines()
    }
    first = metrics(v1, old["sha256"], old["runs"][old["selected_run"] - 1], base)
    manifest = json.loads((expansion / "expansion.json").read_bytes())
    extra = expansion / "extra.jsonl"
    if digest(extra) != manifest["extra_sha256"]:
        raise ValueError("Invalid expansion")
    with extra.open(encoding="utf-8") as f:
        base.update(key(json.loads(line)["text"]) for line in f)
    if len(base) != new["train_rows"]:
        raise ValueError("Wrong corpus size")
    second = metrics(v2, new["sha256"], new, base)
    return dict(
        v1=first,
        v2=second,
        loss_change=second["loss"] - first["loss"],
        perplexity_change_pct=100 * (second["perplexity"] / first["perplexity"] - 1),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("v1", "v2", "expansion", "report"):
        parser.add_argument(name, type=Path)
    print(json.dumps(compare(**vars(parser.parse_args())), indent=2))
