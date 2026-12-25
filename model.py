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


class CausalAttention(nn.Module):
    def __init__(self, cfg):
        super().__init__()
        self.heads = cfg.heads
        self.qkv = nn.Linear(cfg.width, 3 * cfg.width)
        self.out = nn.Linear(cfg.width, cfg.width)
        self.dropout = nn.Dropout(cfg.dropout)
        future = torch.ones(cfg.context, cfg.context, dtype=torch.bool).triu(1)
        self.register_buffer("future", future, persistent=False)

    def forward(self, x):
        batch, length, width = x.shape
        depth = width // self.heads
        q, k, v = self.qkv(x).view(batch, length, 3, self.heads, depth).permute(2, 0, 3, 1, 4)
        scores = (q @ k.transpose(-2, -1)) / math.sqrt(depth)
        scores = scores.masked_fill(self.future[:length, :length], float("-inf"))
        weights = self.dropout(scores.softmax(dim=-1))
        mixed = (weights @ v).transpose(1, 2).reshape(batch, length, width)
        return self.out(mixed)


class DecoderBlock(nn.Module):
    def __init__(self, cfg):
        super().__init__()
        self.attention = nn.Sequential(
            nn.LayerNorm(cfg.width), CausalAttention(cfg), nn.Dropout(cfg.dropout))
        self.ffn = nn.Sequential(
            nn.LayerNorm(cfg.width), nn.Linear(cfg.width, 4 * cfg.width),
            nn.GELU(), nn.Linear(4 * cfg.width, cfg.width), nn.Dropout(cfg.dropout))

    def forward(self, x):
        x = x + self.attention(x)
        return x + self.ffn(x)
