"""Continue v3 SFT. Use validation loss alone to select the checkpoint."""

from pathlib import Path
from sys import argv

from core.train_sft import train


def fit(v3, data, out, resume=False):
    return train(
        v3 / "best.pt",
        data / "base.json",
        data,
        out,
        epochs=12,
        batch=32,
        peak=0.00065,
        resume=resume,
    )


if __name__ == "__main__":
    fit(*map(Path, argv[1:]))
