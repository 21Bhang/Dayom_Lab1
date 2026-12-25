"""Dayom decoder-only GPT. All weights are initialized from scratch."""
from dataclasses import dataclass
import math

import torch
from torch import nn
from torch.nn import functional as F

from nuer_bpe import SPECIAL


@dataclass(frozen=True)
class GPTConfig:
    vocab_size: int = 4096
    context: int = 256
    layers: int = 4
    heads: int = 4
    width: int = 192
    dropout: float = 0.1

    def __post_init__(self):
        for n in (self.vocab_size, self.context, self.layers, self.heads, self.width):
            if type(n) is not int or n < 1:
                raise ValueError("Model dimensions must be positive integers")
        if self.width % self.heads or self.vocab_size <= max(SPECIAL.values()):
            raise ValueError("Check head divisibility and reserved token capacity")
        if not 0 <= self.dropout < 1:
            raise ValueError("Dropout must be in [0, 1)")
