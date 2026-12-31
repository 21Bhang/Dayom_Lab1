"""Prepare additional training records outside the versioned dataset."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unicodedata

from core.corpus_chunks import chunker
from core.corpus_guard import frozen, Guard
from core.corpus_source import read_source
from nuer_bpe import Tokenizer
from core.prepare_nuer import ROOT, OUT


def digest(path):
    h = sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def prepare(paths, out, column=None, context=256):
    if out.exists():
        raise FileExistsError(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent, prefix=".prepare-") as folder:
        stage = Path(folder) / "prepared"
        info = _build(paths, stage, column, context)
        if out.exists():
            raise FileExistsError(out)
        stage.rename(out)
        return info


def _build(paths, out, column, context):
    tokenizer = ROOT / "tokenizer.json"
    split = chunker(Tokenizer.load(tokenizer), context)
    train = frozen("train")
    guard = Guard(train, frozen("validation") + frozen("test"))
    stats = Counter()
    sources = []
    out.mkdir(parents=True, exist_ok=False)
    target = out / "extra.jsonl"
    with target.open("xb") as stream:
        for i, path in enumerate(paths):
            checksum = digest(path)
            count = 0
            for j, raw in enumerate(read_source(path, column)):
                text = " ".join(unicodedata.normalize("NFC", raw).split())
                count += len(text.split())
                stats["source_rows"] += 1
                if not text:
                    stats["empty"] += 1
                for k, chunk in enumerate(split(text)):
                    reason = guard.reject(chunk)
                    if reason:
                        stats[reason] += 1
                        continue
                    guard.add(chunk)
                    row = dict(id=f"extra-{i}-{j}-{k}", text=chunk)
                    stream.write((json.dumps(row, ensure_ascii=False) + "\n").encode())
                    stats["accepted"] += 1
                    stats["added_words"] += len(chunk.split())
            if digest(path) != checksum:
                raise ValueError("Source changed during preparation")
            sources.append(dict(sha256=checksum, words=count))
    if not stats["accepted"]:
        raise ValueError("No new usable Nuer text")
    info = dict(
        sources=sources,
        source_words=sum(s["words"] for s in sources),
        context=context,
        tokenizer=digest(tokenizer),
        course=digest(OUT / "manifest.json"),
        stats=dict(stats),
        train_words=sum(len(t.split()) for t in train) + stats["added_words"],
        extra_sha256=digest(target),
    )
    (out / "expansion.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    return info


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    cli.add_argument("paths", nargs="+", type=Path)
    cli.add_argument("--column")
    print(json.dumps(prepare(**vars(cli.parse_args())), indent=2))
