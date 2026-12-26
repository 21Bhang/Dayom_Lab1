"""Offline terminal chat using complete turns and Dayom role IDs."""

import argparse
from pathlib import Path
import torch

from gpt_io import load_weights, decode_generated
from nuer_bpe import SPECIAL
from sft_format import encode


def prefix(tok, turns, context, limit):
    if not 1 <= limit < context or len(turns) % 2 != 1:
        raise ValueError("Use a positive reply budget and end on a user turn")
    for i in range(0, len(turns), 2):
        try:
            return encode(tok, turns[i:], context - limit, prompt=True)
        except ValueError as exc:
            if str(exc) != "Prompt exceeds context":
                raise
    raise ValueError("Shorten the latest message")


def reply(model, tok, turns, limit=48, temperature=0.0):
    ids = prefix(tok, turns, model.cfg.context, limit)
    x = torch.tensor([ids], device=model.token.weight.device)
    output = model.generate(x, max_new_tokens=limit, temperature=temperature)
    tokens = output[0, len(ids) :].tolist()
    return decode_generated(tok, tokens).strip(), tokens[-1] != SPECIAL["end"]


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("weights", type=Path)
    cli.add_argument("--temperature", type=float, default=0.0)
    args = cli.parse_args()
    torch.set_num_threads(2)
    model, tokenizer = load_weights(args.weights)
    history = []
    print("Experimental Nuer chat. /reset clears memory. /quit exits.")
    while True:
        try:
            text = input("You > ").strip()
        except (KeyboardInterrupt, EOFError):
            break
        if text == "/quit":
            break
        if text == "/reset":
            history.clear()
            continue
        if not text:
            continue
        try:
            answer, capped = reply(
                model, tokenizer, [*history, text], temperature=args.temperature
            )
        except ValueError as error:
            print(error)
            continue
        print("Dayom >", answer or "[no response]", "[limit]" if capped else "")
        if answer:
            history = [*history, text, answer][-32:]
