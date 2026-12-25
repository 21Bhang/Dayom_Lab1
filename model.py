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


class NuerGPT(nn.Module):
    def __init__(self, cfg=GPTConfig()):
        super().__init__()
        self.cfg = cfg
        self.token = nn.Embedding(cfg.vocab_size, cfg.width)
        self.position = nn.Embedding(cfg.context, cfg.width)
        self.dropout = nn.Dropout(cfg.dropout)
        self.blocks = nn.Sequential(*(DecoderBlock(cfg) for _ in range(cfg.layers)))
        self.norm = nn.LayerNorm(cfg.width)
        self.apply(self._init_weights)

    @staticmethod
    def _init_weights(module):
        if isinstance(module, (nn.Embedding, nn.Linear)):
            nn.init.normal_(module.weight, std=0.02)
            if isinstance(module, nn.Linear):
                nn.init.zeros_(module.bias)

    def forward(self, ids, targets=None):
        """Accept [batch, time] IDs and optionally already shifted target IDs."""
        if ids.ndim != 2 or not ids.numel() or ids.size(1) > self.cfg.context:
            raise ValueError("Expected a nonempty batch within the context limit")
        pos = torch.arange(ids.size(1), device=ids.device)
        x = self.dropout(self.token(ids) + self.position(pos))
        hidden = self.norm(self.blocks(x))
        logits = F.linear(hidden, self.token.weight)
        loss = None
        if targets is not None:
            if targets.shape != ids.shape or not (targets != -100).any():
                raise ValueError("Targets must match input shape and include a scored token")
            loss = F.cross_entropy(logits.flatten(0, 1), targets.flatten(), ignore_index=-100)
        return logits, loss

    def parameter_count(self):
        return sum(p.numel() for p in self.parameters())
