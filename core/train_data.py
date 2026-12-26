"""Verified, length-bucketed passage batches for next-token prediction."""

from hashlib import sha256
import json

import torch

from gpt_io import BPE, DATA
from nuer_bpe import SPECIAL


def corpus(tokenizer, name, context):
    if name not in ("train", "validation"):
        raise ValueError("Only train and validation are available to pretraining")
    root = DATA / "splits"
    raw = (root / (name + ".jsonl")).read_bytes()
    manifest = json.loads((root / "manifest.json").read_bytes())["files"][name]
    digest = sha256(raw).hexdigest()
    if (
        digest != manifest["sha256"]
        or digest != json.loads(BPE.read_bytes())[name + "_sha256"]
    ):
        raise ValueError("Split checksum mismatch")
    rows = []
    for line in raw.splitlines():
        ids = tokenizer.encode(json.loads(line)["text"])
        if not ids or len(ids) + 1 > context:
            raise ValueError("Empty or oversized passage")
        rows.append([SPECIAL["end"], *ids, SPECIAL["end"]])
    if not rows or len(rows) != manifest["rows"]:
        raise ValueError("Unexpected record count")
    return rows


def batches(rows, size, seed=None):
    rng = torch.Generator().manual_seed(seed or 0)
    indices = list(range(len(rows)))
    if seed is not None:
        indices = torch.randperm(len(rows), generator=rng).tolist()
    indices.sort(key=lambda i: len(rows[i]))
    chunks = [indices[i : i + size] for i in range(0, len(rows), size)]
    if seed is not None:
        chunks = [
            chunks[i] for i in torch.randperm(len(chunks), generator=rng).tolist()
        ]
    for chunk in chunks:
        seqs = [torch.tensor(rows[i]) for i in chunk]
        padded = torch.nn.utils.rnn.pad_sequence(
            seqs, batch_first=True, padding_value=-100
        )
        yield padded[:, :-1].clamp_min(0), padded[:, 1:]
