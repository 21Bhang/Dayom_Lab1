"""Mean negative log likelihood in nats per scored token."""

from collections import Counter
import math

import torch


def bigram_loss(train, valid, vocab, alpha=0.01):
    counts = Counter((a, b) for row in train for a, b in zip(row, row[1:]))
    totals = Counter(a for row in train for a in row[:-1])
    losses = [
        -math.log((counts[a, b] + alpha) / (totals[a] + alpha * vocab))
        for row in valid
        for a, b in zip(row, row[1:])
    ]
    return sum(losses) / len(losses)


@torch.no_grad()
def evaluate(model, batches, device):
    training = model.training
    model.eval()
    try:
        total = tokens = 0
        for x, y in batches:
            n = int((y != -100).sum())
            if not n:
                continue
            loss = model(x.to(device), y.to(device))[1].item()
            if not math.isfinite(loss):
                raise FloatingPointError("Non-finite validation loss")
            total += n * loss
            tokens += n
        if not tokens:
            raise ValueError("Validation requires at least one scored token")
        return total / tokens
    finally:
        model.train(training)
