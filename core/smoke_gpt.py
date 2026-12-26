"""Verify the default model by fitting a fixed training batch on CPU."""

from itertools import islice
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import torch

from gpt_io import DATA, from_tokenizer, text_batch, save_weights, load_weights


def main():
    torch.manual_seed(42)
    torch.set_num_threads(2)
    model, tokenizer = from_tokenizer()
    with (DATA / "splits/train.jsonl").open(encoding="utf-8") as source:
        texts = [json.loads(line)["text"] for line in islice(source, 8)]
    x, y = text_batch(tokenizer, texts, model.cfg.context)
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.001)
    print(f"Parameters: {model.parameter_count():,}, vocabulary: {tokenizer.size}")
    with torch.no_grad():
        _, initial = model.eval()(x, y)
    model.train()
    for _ in range(10):
        optimizer.zero_grad(set_to_none=True)
        _, loss = model(x, y)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0, error_if_nonfinite=True)
        optimizer.step()
    with torch.no_grad(), TemporaryDirectory() as folder:
        logits, final = model.eval()(x, y)
        if not final < initial:
            raise RuntimeError("Fixed-batch loss did not decrease")
        path = Path(folder) / "trial.pt"
        save_weights(path, model)
        restored, _ = load_weights(path)
        torch.testing.assert_close(restored(x)[0], logits, rtol=0, atol=0)
        print(f"Fixed-batch loss: {initial.item():.4f} -> {final.item():.4f}")
        print("Checkpoint logits identical")


if __name__ == "__main__":
    main()
