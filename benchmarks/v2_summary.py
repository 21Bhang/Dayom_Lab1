"""Export only aggregate training metrics after checking the private run."""

import argparse
import json
import math
from pathlib import Path
from core.prepare_expansion import digest


def validate(run, inventory):
    cfg = run["config"]
    if (
        run["train_rows"] != inventory["combined_rows"]
        or cfg["extra_rows"] != inventory["chunks"]["accepted"]
    ):
        raise ValueError("Corpus size mismatch")
    history = run["history"]
    if not history or run["best"] != min(history, key=lambda x: x["validation"]):
        raise ValueError("Unexpected checkpoint selection")
    steps = math.ceil(run["train_rows"] / cfg["batch"])
    total = steps * cfg["epochs"]
    if run["step"] != total and run["stale"] < cfg["patience"]:
        raise ValueError("Training still in progress")
    if (history[-1]["step"], history[-1]["tokens"]) != (run["step"], run["tokens"]):
        raise ValueError("Inconsistent token accounting")
    for item in history:
        if not math.isclose(math.exp(item["validation"]), item["perplexity"]):
            raise ValueError("Perplexity mismatch")


def export(folder, expansion, inventory):
    run = json.loads((folder / "metrics.json").read_bytes())
    if run["config"]["expansion"] != digest(expansion / "expansion.json"):
        raise ValueError("Wrong expansion")
    validate(run, inventory)
    fields = (
        "train_rows",
        "validation_rows",
        "step",
        "tokens",
        "parameters",
        "initial",
        "bigram",
        "best",
        "history",
        "seconds",
    )
    result = {name: run[name] for name in fields}
    result["config"] = {
        k: run["config"][k]
        for k in (
            "epochs",
            "batch",
            "lr",
            "seed",
            "device",
            "interval",
            "threads",
            "patience",
            "torch",
            "tokenizer",
            "manifest",
            "code",
        )
    }
    result["sha256"] = digest(folder / "best.pt")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("folder", "expansion", "inventory"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    print(
        json.dumps(
            export(
                args.folder, args.expansion, json.loads(args.inventory.read_bytes())
            ),
            indent=2,
        )
    )
