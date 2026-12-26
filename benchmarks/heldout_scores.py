"""Teacher-forced scoring on the same tokens as the training baseline."""

import math
import torch
from torch.nn import functional as F

from nuer_bpe import SPECIAL
from core.train_data import batches
from core.train_metrics import bigram_loss


@torch.inference_mode()
def score(model, rows):
    model.eval()
    loss = n = hits = lexical = lexical_hits = 0
    for x, y in batches(rows, 16):
        logits, _ = model(x)
        keep = y != -100
        content = keep & (y != SPECIAL["end"])
        correct = logits.argmax(-1) == y
        loss += (
            F.cross_entropy(logits[keep], y[keep], reduction="none")
            .double()
            .sum()
            .item()
        )
        n += int(keep.sum())
        hits += int((correct & keep).sum())
        lexical += int(content.sum())
        lexical_hits += int((correct & content).sum())
    return dict(
        rows=len(rows),
        targets=n,
        loss=loss / n,
        perplexity=math.exp(loss / n),
        correct=hits,
        accuracy=hits / n,
        text_targets=lexical,
        text_correct=lexical_hits,
        text_accuracy=lexical_hits / lexical,
    )


def compare(model, train, test):
    result = score(model, test)
    baseline = bigram_loss(train, test, model.cfg.vocab_size, alpha=0.01)
    result.update(
        bigram_loss=baseline,
        bigram_perplexity=math.exp(baseline),
        loss_gap=result["loss"] - baseline,
    )
    return result
