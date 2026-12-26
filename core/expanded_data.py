"""Load a completed private expansion without changing the v1 corpus."""

import json
from hashlib import sha256

from core.corpus_guard import Guard, frozen
from nuer_bpe import SPECIAL
from core.prepare_expansion import digest, ROOT, OUT


def load_extra(folder, tokenizer, context):
    raw = (folder / "expansion.json").read_bytes()
    info = json.loads(raw)
    if (
        info["tokenizer"] != digest(ROOT / "tokenizer.json")
        or info["course"] != digest(OUT / "manifest.json")
        or context != info["context"]
    ):
        raise ValueError("Expansion configuration mismatch")
    guard = Guard(frozen("train"), frozen("validation") + frozen("test"))
    rows = []
    checksum = sha256()
    end = SPECIAL["end"]
    with (folder / "extra.jsonl").open("rb") as data:
        for line in data:
            checksum.update(line)
            text = json.loads(line)["text"]
            if guard.reject(text):
                raise ValueError("Expansion contains invalid or overlapping text")
            guard.add(text)
            ids = tokenizer.encode(text)
            if not ids or len(ids) >= context or tokenizer.decode(ids) != text:
                raise ValueError("Invalid tokenization")
            rows.append([end, *ids, end])
    if (
        not rows
        or len(rows) != info["stats"]["accepted"]
        or checksum.hexdigest() != info["extra_sha256"]
    ):
        raise ValueError("Expansion integrity failure")
    return rows, sha256(raw).hexdigest()
