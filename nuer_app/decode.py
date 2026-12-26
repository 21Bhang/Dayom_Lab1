import torch
from nuer_bpe import SPECIAL
from gpt_io import decode_generated
def tensor(ids):
    if not ids:
        raise ValueError("Empty prompt")
    return torch.tensor([ids], dtype=torch.long)
