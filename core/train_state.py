"""Atomic local training state and learning-rate schedule."""

import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import torch


def rate(step, total, peak):
    warmup = max(1, total // 20)
    if step <= warmup:
        return peak * step / warmup
    phase = (step - warmup) / (total - warmup)
    return peak * (0.55 + 0.45 * math.cos(math.pi * phase))


def save_state(path, model, optimizer, progress, device):
    tmp = path.with_suffix(".tmp")
    torch.save(
        dict(
            weights=model.state_dict(),
            optimizer=optimizer.state_dict(),
            cpu=torch.get_rng_state(),
            progress=progress,
            cuda=torch.cuda.get_rng_state() if device == "cuda" else None,
        ),
        tmp,
    )
    tmp.replace(path)


def restore(path, model, optimizer, config):
    state = torch.load(path, map_location="cpu", weights_only=True)
    progress = state["progress"]
    if progress["config"] != config:
        raise ValueError("Resume requires matching settings, tokenizer, data and code")
    model.load_state_dict(state["weights"])
    optimizer.load_state_dict(state["optimizer"])
    torch.set_rng_state(state["cpu"])
    if state["cuda"] is not None:
        torch.cuda.set_rng_state(state["cuda"])
    return progress


def write_metrics(out, progress):
    """Publish a complete JSON snapshot of the committed checkpoint."""
    with TemporaryDirectory(dir=out) as folder:
        tmp = Path(folder) / "metrics.json"
        tmp.write_text(json.dumps(progress, indent=2, allow_nan=False) + "\n", encoding="utf8")
        tmp.replace(out / "metrics.json")
