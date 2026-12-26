"""Generate a short Nuer continuation from a trusted Dayom inference file."""

import argparse
import unicodedata

import torch

from gpt_io import load_weights, decode_generated
from nuer_bpe import SPECIAL


def complete(model, tokenizer, text, length=32, temperature=0.0):
    start = [SPECIAL["end"]] + tokenizer.encode(unicodedata.normalize("NFC", text))
    if len(start) > model.cfg.context:
        raise ValueError("Prompt exceeds the model context")
    prompt = torch.tensor([start], device=model.token.weight.device)
    result = model.generate(prompt, max_new_tokens=length, temperature=temperature)
    return decode_generated(tokenizer, result[0, len(start) :].tolist())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("weights")
    parser.add_argument("prompt")
    parser.add_argument("--length", type=int, default=32)
    parser.add_argument("--temperature", type=float, default=0.0)
    args = parser.parse_args()
    torch.set_num_threads(2)
    model, tokenizer = load_weights(args.weights)
    print(
        args.prompt
        + complete(model, tokenizer, args.prompt, args.length, args.temperature)
    )
