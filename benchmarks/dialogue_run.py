"""Run the selected checkpoint once per conversation without gold history."""

import argparse
import json
from pathlib import Path

import torch

from chat_sft import reply
from benchmarks.dialogue_screen import cases, digest, LOCK, sources, screen
from gpt_io import load_weights
from sft_format import encode


def converse(users, respond):
    turns, replies = [], []
    for message in users:
        turns.append(message)
        text, capped = respond(list(turns))
        replies.append({"text": text, "capped": capped})
        if not text.strip():
            break
        turns.append(text)
    return replies


def run(base, expansion, dialogue, run_dir, scores, out):
    torch.set_num_threads(2)
    rows = cases()
    screen(rows, sources(base, expansion, dialogue, run_dir))
    expected = json.loads(scores.read_bytes())["v3"]["sha256"]
    path = run_dir / "best.pt"
    if digest(path) != expected:
        raise ValueError("Wrong v3 checkpoint")
    model, tok = load_weights(path)

    def respond(turns):
        encode(tok, turns, model.cfg.context - 48, prompt=True)
        return reply(model, tok, turns, limit=48, temperature=0)

    for row in rows:
        row["replies"] = converse(row["users"], respond)
    out.mkdir(parents=True, exist_ok=False)
    result = dict(
        checkpoint=expected,
        cases=LOCK,
        torch=str(torch.__version__),
        data=digest(dialogue / "manifest.json"),
        rows=rows,
    )
    (out / "answers.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf8"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("base", "expansion", "dialogue", "run_dir", "scores", "out"):
        parser.add_argument(name, type=Path)
    run(**vars(parser.parse_args()))
