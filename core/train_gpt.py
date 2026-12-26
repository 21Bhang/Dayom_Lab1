"""Pretrain the Dayom decoder from random weights or resume a trusted run."""

import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import time

import torch

from gpt_io import BPE, DATA, from_tokenizer, save_weights
from core.train_data import corpus, batches
from core.train_metrics import bigram_loss, evaluate
from core.train_state import rate, restore, save_state


def run(
    out,
    epochs=12,
    batch=32,
    lr=0.0006,
    seed=42,
    device="cpu",
    resume=False,
    patience=3,
    interval=100,
    threads=2,
    expansion=None,
):
    if (
        min(epochs, batch, patience, interval, threads) < 1
        or not math.isfinite(lr)
        or lr <= 0
    ):
        raise ValueError("Use positive training settings")
    torch.set_num_threads(threads)
    torch.manual_seed(seed)
    model, tokenizer = from_tokenizer()
    model.to(device)
    train, valid = [
        corpus(tokenizer, split, model.cfg.context) for split in ("train", "validation")
    ]
    validation = list(batches(valid, batch))
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01)
    files = [
        "train_gpt.py",
        "train_data.py",
        "train_metrics.py",
        "train_state.py",
        "model.py",
        "gpt_io.py",
        "nuer_bpe.py",
    ]
    config = dict(
        epochs=epochs,
        batch=batch,
        lr=lr,
        seed=seed,
        device=device,
        patience=patience,
        interval=interval,
        threads=threads,
        torch=str(torch.__version__),
        tokenizer=sha256(BPE.read_bytes()).hexdigest(),
        manifest=sha256((DATA / "splits/manifest.json").read_bytes()).hexdigest(),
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
            for f in files
        },
    )
    if expansion is not None:
        from core.expanded_data import load_extra

        extra, fingerprint = load_extra(expansion, tokenizer, model.cfg.context)
        train.extend(extra)
        config["expansion"] = fingerprint
        config["extra_rows"] = len(extra)
        for name in (
            "expanded_data.py",
            "corpus_guard.py",
            "prepare_nuer.py",
            "prepare_expansion.py",
            "corpus_chunks.py",
            "corpus_source.py",
        ):
            config["code"][name] = sha256(
                Path(__file__).with_name(name).read_bytes()
            ).hexdigest()
    steps = math.ceil(len(train) / batch)
    total = epochs * steps
    latest = out / "latest.pt"
    best = out / "best.pt"
    if resume:
        p = restore(latest, model, optimizer, config)
        if not best.exists():
            raise FileNotFoundError(best)
    else:
        out.mkdir(parents=True, exist_ok=False)
        p = dict(
            config=config,
            step=0,
            tokens=0,
            history=[],
            stale=0,
            best=None,
            parameters=model.parameter_count(),
            train_rows=len(train),
            validation_rows=len(valid),
            initial=evaluate(model, validation, device),
            bigram=bigram_loss(train, valid, tokenizer.size),
            seconds=0.0,
        )
        print("Initial", p["initial"], "bigram", p["bigram"], flush=True)
    start = time.monotonic()
    elapsed = p["seconds"]
    running = count = 0
    for epoch in range(p["step"] // steps, epochs):
        for i, (x, y) in enumerate(batches(train, batch, seed + epoch)):
            step = epoch * steps + i + 1
            if step <= p["step"]:
                continue
            if p["stale"] >= patience:
                return p
            model.train()
            optimizer.param_groups[0]["lr"] = rate(step, total, lr)
            optimizer.zero_grad(set_to_none=True)
            loss = model(x.to(device), y.to(device))[1]
            loss.backward()
            torch.nn.utils.clip_grad_norm_(
                model.parameters(), 1.0, error_if_nonfinite=True
            )
            optimizer.step()
            n = int((y != -100).sum())
            running += loss.item() * n
            count += n
            p["tokens"] += n
            p["step"] = step
            if step % interval and step != total:
                continue
            val = evaluate(model, validation, device)
            entry = dict(
                step=step,
                tokens=p["tokens"],
                train=running / count,
                validation=val,
                perplexity=math.exp(val),
                lr=optimizer.param_groups[0]["lr"],
            )
            p["history"].append(entry)
            print(entry, flush=True)
            running = count = 0
            if p["best"] is None or val < p["best"]["validation"]:
                p["best"], p["stale"] = entry, 0
                tmp = out / "best.pending"
                tmp.unlink(missing_ok=True)
                save_weights(tmp, model)
                tmp.replace(best)
            else:
                p["stale"] += 1
            p["seconds"] = elapsed + time.monotonic() - start
            save_state(latest, model, optimizer, p, device)
            (out / "metrics.json").write_text(
                json.dumps(p, indent=2) + "\n", encoding="utf-8"
            )
    return p


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    cli.add_argument(
        "--device",
        choices=["cpu", "cuda"],
        default="cuda" if torch.cuda.is_available() else "cpu",
    )
    cli.add_argument("--expansion", type=Path, help="Private prepared corpus directory")
    cli.add_argument("--resume", action="store_true")
    for name, default in dict(
        epochs=12, batch=32, lr=0.0006, seed=42, patience=3, interval=100, threads=2
    ).items():
        cli.add_argument("--" + name, type=type(default), default=default)
    run(**vars(cli.parse_args()))
