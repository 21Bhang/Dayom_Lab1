"""Supervised dialogue tuning from the selected Dayom v2 checkpoint."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import torch

from gpt_io import load_weights, save_weights
from sft_format import batches, encode
from core.train_metrics import evaluate
from core.train_state import rate, save_state, restore


def read_split(folder, name):
    manifest = json.loads((folder / "manifest.json").read_bytes())
    data = (folder / (name + ".jsonl")).read_bytes()
    spec = manifest["splits"][name]
    if sha256(data).hexdigest() != spec["sha256"]:
        raise ValueError("Wrong SFT split")
    rows = [json.loads(line) for line in data.splitlines()]
    if not rows or len(rows) != spec["rows"]:
        raise ValueError("Missing SFT examples")
    return rows


def train(
    weights,
    report,
    folder,
    out,
    epochs=10,
    batch=16,
    peak=0.00025,
    patience=3,
    seed=42,
    resume=False,
    device="cpu",
):
    if min(epochs, batch, peak, patience) <= 0:
        raise ValueError("Positive settings required")
    torch.set_num_threads(3)
    torch.manual_seed(seed)
    base = sha256(weights.read_bytes()).hexdigest()
    if json.loads(report.read_bytes())["sha256"] != base:
        raise ValueError("Wrong base checkpoint")
    model, tokenizer = load_weights(weights)
    model.to(device)
    config = dict(
        base=base,
        dataset=sha256((folder / "manifest.json").read_bytes()).hexdigest(),
        batch=batch,
        epochs=epochs,
        peak=peak,
        patience=patience,
        seed=seed,
        device=device,
        torch=str(torch.__version__),
        code={
            f: sha256(
                (
                    Path(__file__).parent
                    / (
                        ".."
                        if f
                        in {"model.py", "gpt_io.py", "nuer_bpe.py", "sft_format.py"}
                        else "."
                    )
                    / f
                ).read_bytes()
            ).hexdigest()
            for f in ("model.py", "train_sft.py", "sft_format.py", "train_state.py")
        },
    )

    def examples(name):
        return [
            encode(tokenizer, r["turns"], model.cfg.context)
            for r in read_split(folder, name)
        ]

    data = examples("train")
    valid = list(batches(examples("validation"), batch))
    optimizer = torch.optim.AdamW(model.parameters(), lr=peak, weight_decay=0.01)
    latest = out / "latest.pt"
    if resume:
        state = restore(latest, model, optimizer, config)
        if not (out / "best.pt").is_file():
            raise FileNotFoundError("Missing best.pt")
    else:
        out.mkdir(parents=True, exist_ok=False)
        state = dict(
            config=config,
            step=0,
            epoch=0,
            stale=0,
            tokens=0,
            history=[],
            initial=evaluate(model, valid, device),
            best=None,
        )
    total = epochs * ((len(data) + batch - 1) // batch)
    for epoch in range(state["epoch"], epochs):
        if state["stale"] >= patience:
            break
        model.train()
        total_loss = count = 0
        for x, y in batches(data, batch, seed + epoch):
            state["step"] += 1
            optimizer.param_groups[0]["lr"] = rate(state["step"], total, peak)
            optimizer.zero_grad(set_to_none=True)
            loss = model(x.to(device), y.to(device))[1]
            loss.backward()
            torch.nn.utils.clip_grad_norm_(
                model.parameters(), 1.0, error_if_nonfinite=True
            )
            optimizer.step()
            n = int((y != -100).sum())
            count += n
            total_loss += loss.item() * n
        val = evaluate(model, valid, device)
        state["tokens"] += count
        state["epoch"] = epoch + 1
        record = dict(
            epoch=epoch + 1,
            step=state["step"],
            train=total_loss / count,
            validation=val,
        )
        state["history"].append(record)
        print(record, flush=True)
        if state["best"] is None or val < state["best"]["validation"]:
            pending = out / "candidate.pt"
            pending.unlink(missing_ok=True)
            save_weights(pending, model)
            pending.replace(out / "best.pt")
            state["best"], state["stale"] = record, 0
        else:
            state["stale"] += 1
        save_state(latest, model, optimizer, state, device)
        (out / "metrics.json").write_text(json.dumps(state, indent=2), encoding="utf8")
    return state


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("weights", "report", "folder", "out"):
        cli.add_argument(name, type=Path)
    for name, value in dict(
        epochs=10, batch=16, peak=0.00025, patience=3, seed=42
    ).items():
        cli.add_argument("--" + name, type=type(value), default=value)
    cli.add_argument("--resume", action="store_true")
    cli.add_argument("--device", choices=["cpu", "cuda"], default="cpu")
    train(**vars(cli.parse_args()))
