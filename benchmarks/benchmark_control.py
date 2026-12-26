"""Post-hoc format sensitivity check. Never replace the primary scores."""

import argparse
import json
from pathlib import Path

import torch
from benchmarks.benchmark_metrics import answers, flags
from benchmarks.benchmark_screen import digest
from gpt_io import load_weights, decode_generated
from nuer_bpe import SPECIAL


def control(folder, weights):
    torch.set_num_threads(2)
    primary = json.loads((folder / "answers.json").read_bytes())
    if digest(weights) != primary["checkpoint"]:
        raise ValueError("Use the original evaluation checkpoint")
    model, tok = load_weights(weights)
    rows = []
    for case in answers(folder):
        if case["group"] != "everyday":
            continue
        text = case["prompt"].removeprefix("A: ").removesuffix("\nB:")
        ids = [SPECIAL["end"]] + tok.encode(text)
        result = model.generate(torch.tensor([ids]), max_new_tokens=24, temperature=0)
        generated = result[0, len(ids) :].tolist()
        changed = dict(
            case,
            prompt=text,
            output=decode_generated(tok, generated),
            capped=generated[-1] != SPECIAL["end"],
        )
        before = flags(case, set())["no_letters"]
        after = flags(changed, set())["no_letters"]
        rows.append(
            dict(
                id=case["id"],
                prefix=text,
                output=changed["output"],
                before_letters=1 - before,
                after_letters=1 - after,
            )
        )
    with (folder / "control.json").open("x", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)
    return {k: sum(row[k] for row in rows) for k in ("before_letters", "after_letters")}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("weights", type=Path)
    print(control(**vars(parser.parse_args())))
