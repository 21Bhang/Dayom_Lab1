"""Generate private v2 benchmark answers after all integrity checks."""

import argparse
import json
from pathlib import Path

import torch

from benchmarks.benchmark_screen import CASES, digest, read_cases, screen
from gpt_io import BPE, load_weights, decode_generated
from nuer_bpe import SPECIAL


def generate(folder, expansion, report, out):
    expected = CASES.with_suffix(".sha256").read_text().split()[0]
    if digest(CASES) != expected:
        raise ValueError("Changed challenge set")
    summary = json.loads(report.read_bytes())
    weights = folder / "best.pt"
    if (
        digest(weights) != summary["sha256"]
        or digest(BPE) != summary["config"]["tokenizer"]
    ):
        raise ValueError("Checkpoint or tokenizer mismatch")
    rows = read_cases()
    screen(rows, expansion, folder / "metrics.json")
    torch.set_num_threads(2)
    model, tok = load_weights(weights)
    end = SPECIAL["end"]
    for row in rows:
        ids = [end] + tok.encode(row["prompt"])
        if len(ids) + 24 > model.cfg.context or tok.decode(ids) != row["prompt"]:
            raise ValueError(row["id"])
        output = model.generate(torch.tensor([ids]), max_new_tokens=24, temperature=0)
        suffix = output[0, len(ids) :].tolist()
        row.update(output=decode_generated(tok, suffix), capped=suffix[-1] != end)
    out.mkdir(parents=True, exist_ok=False)
    payload = dict(
        checkpoint=digest(weights),
        cases=expected,
        torch=str(torch.__version__),
        max_new_tokens=24,
        temperature=0,
        rows=rows,
    )
    (out / "answers.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf8"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("folder", "expansion", "report", "out"):
        parser.add_argument(name, type=Path)
    generate(**vars(parser.parse_args()))
