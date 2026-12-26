"""Compare both models on reserved dialogues using a shared role format."""

import argparse
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import torch

from chat_sft import reply
from benchmarks.completion_checks import check, normalize
from gpt_io import load_weights
from core.prepare_nuer import key
from sft_format import encode, batches
from core.train_metrics import evaluate
from core.train_sft import read_split


def summarize(rows):
    counts = {
        k: sum(r[k] for r in rows)
        for k in (
            "empty",
            "exact",
            "repeated_trigram",
            "replacement",
            "capped",
            "train_match",
        )
    }
    return dict(
        n=len(rows),
        mean_word_f1=sum(r["word_f1"] for r in rows) / len(rows),
        distinct=len({r["answer"] for r in rows if r["answer"]}),
        **counts,
    )


def measure(weights, rows, known):
    model, tok = load_weights(weights)
    examples = [encode(tok, r["turns"], model.cfg.context) for r in rows]
    loss = evaluate(model, batches(examples, 16), "cpu")
    outputs = []
    repeats = Counter()
    for row in rows:
        turns = row["turns"]
        answer, capped = reply(model, tok, turns[:-1])
        flags = check("", answer, turns[-1], known)
        outputs.append(
            dict(
                source=row["source"],
                kind=row["kind"],
                answer=answer,
                reference=turns[-1],
                capped=capped,
                **flags,
            )
        )
        if row["kind"] == "synthetic_repeat":
            repeats["attempts"] += 1
            first, _ = reply(model, tok, turns[:1])
            if first:
                repeats["nonempty_first"] += 1
                second, _ = reply(model, tok, [turns[0], first, turns[2]])
                repeats["reproduced"] += int(normalize(first) == normalize(second))
    return dict(
        loss=loss,
        perplexity=math.exp(loss),
        final_reply=summarize(outputs),
        free_repeat=dict(repeats),
        sha256=sha256(weights.read_bytes()).hexdigest(),
        by_kind={
            k: summarize([r for r in outputs if r["kind"] == k])
            for k in sorted({r["kind"] for r in outputs})
        },
    ), outputs


def compare(base, run, folder, out):
    torch.set_num_threads(2)
    config = json.loads((run / "metrics.json").read_bytes())["config"]
    if (
        sha256(base.read_bytes()).hexdigest() != config["base"]
        or sha256((folder / "manifest.json").read_bytes()).hexdigest()
        != config["dataset"]
    ):
        raise ValueError("Wrong source model or dialogue manifest")
    train, validation, test = (
        read_split(folder, n) for n in ("train", "validation", "test")
    )
    groups = set()
    prompts = set()
    for split in (train, validation, test):
        current = {r["group"] for r in split}
        users = {key(t) for r in split for t in r["turns"][::2]}
        if groups & current or prompts & users:
            raise ValueError("SFT partition overlap")
        groups.update(current)
        prompts.update(users)
    known = {key(t) for r in train for t in r["turns"][1::2]}
    results = {}
    out.mkdir(parents=True, exist_ok=False)
    for version, weights in [("v2", base), ("v3", run / "best.pt")]:
        results[version], answers = measure(weights, test, known)
        (out / (version + ".json")).write_text(
            json.dumps(answers, ensure_ascii=False, indent=2), encoding="utf8"
        )
    (out / "scores.json").write_text(json.dumps(results, indent=2), encoding="utf8")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for field in ("base", "run", "folder", "out"):
        cli.add_argument(field, type=Path)
    compare(**vars(cli.parse_args()))
