import torch
from nuer_bpe import SPECIAL
from gpt_io import decode_generated


def tensor(ids):
    if not ids:
        raise ValueError("Empty prompt")
    return torch.tensor([ids], dtype=torch.long)


def scale(temperature):
    return 0.0 if temperature < 1e-6 else temperature


@torch.inference_mode()
def generate(model, ids, limit, temperature):
    return model.generate(
        tensor(ids), max_new_tokens=limit, temperature=scale(temperature)
    )


def suffix(output, length):
    return output[0, length:].tolist()


def finish(tokens):
    return "stop" if tokens and tokens[-1] == SPECIAL["end"] else "length"


def text(tok, tokens):
    value = decode_generated(tok, tokens)
    return (value.rstrip("�") if finish(tokens) == "length" else value).strip()


def result(tok, tokens):
    return text(tok, tokens), len(tokens), finish(tokens)


def decode(model, tok, ids, limit, temperature):
    output = generate(model, ids, limit, temperature)
    return result(tok, suffix(output, len(ids)))
