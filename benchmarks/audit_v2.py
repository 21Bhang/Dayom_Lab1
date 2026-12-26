"""Summarize private bilingual exports without emitting text or filenames."""

import argparse
import json
from pathlib import Path

from core.prepare_expansion import digest
from core.corpus_guard import frozen


def audit(folder, paths):
    info = json.loads((folder / "expansion.json").read_bytes())
    expected = {s["sha256"]: s["words"] for s in info["sources"]}
    if len(expected) != len(info["sources"]):
        raise ValueError("Repeated source file")
    pairs = english = nuer = excluded = unpaired = 0
    for path in paths:
        checksum = digest(path)
        with path.open(encoding="utf-8-sig") as f:
            if checksum not in expected:
                for line in f:
                    if line.strip():
                        item = json.loads(line)
                        if set(item) != {"data"} or not isinstance(item["data"], str):
                            raise ValueError("Unrecognized input")
                        unpaired += 1
                excluded += 1
                continue
            rows = json.load(f)
        words = sum(len(r["nus"].split()) for r in rows)
        if words != expected.pop(checksum):
            raise ValueError("Source count mismatch")
        pairs += len(rows)
        english += sum(len(r["english"].split()) for r in rows)
        nuer += words
    if (
        expected
        or nuer != info["source_words"]
        or pairs != info["stats"]["source_rows"]
    ):
        raise ValueError("Incomplete inventory")
    extra = folder / "extra.jsonl"
    if digest(extra) != info["extra_sha256"]:
        raise ValueError("Prepared data changed")
    with extra.open(encoding="utf8") as f:
        sizes = [len(json.loads(line)["text"].split()) for line in f]
    base = frozen("train")
    original = sum(len(t.split()) for t in base)
    if (
        len(sizes) != info["stats"]["accepted"]
        or sum(sizes) != info["stats"]["added_words"]
        or original + sum(sizes) != info["train_words"]
    ):
        raise ValueError("Training counts disagree")
    return dict(
        bilingual_files=len(info["sources"]),
        pairs=pairs,
        nuer_words=nuer,
        english_words=english,
        excluded_files=excluded,
        unpaired_rows=unpaired,
        base_rows=len(base),
        base_words=original,
        chunks=info["stats"],
        combined_rows=len(base) + len(sizes),
        combined_words=original + sum(sizes),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("paths", nargs="+", type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.folder, args.paths), indent=2))
