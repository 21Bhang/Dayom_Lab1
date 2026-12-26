"""Run the locked assessment without writing private outputs to GitHub."""

import argparse
import json
from pathlib import Path

import torch
from benchmarks.completion_checks import check
from gpt_io import decode_generated
from benchmarks.heldout_data import verify, encode_rows
from benchmarks.heldout_scores import compare, score
from nuer_bpe import SPECIAL
from core.prepare_nuer import key


def completions(model, tok, rows, training):
    cache = {}
    records = []
    end = SPECIAL["end"]
    for row in rows:
        parts = row["text"].split(maxsplit=1)
        if len(parts) < 2:
            continue
        prompt, ref = parts
        if prompt not in cache:
            start = [end] + tok.encode(prompt)
            output = model.generate(
                torch.tensor([start]), max_new_tokens=24, temperature=0
            )
            ids = output[0, len(start) :].tolist()
            cache[prompt] = decode_generated(tok, ids), ids[-1] != end
        text, capped = cache[prompt]
        flags = check(prompt, text, ref, training)
        records.append(
            dict(
                id=row["id"],
                prompt=prompt,
                reference=ref,
                generated=text,
                capped=capped,
                **flags,
            )
        )
    counts = {
        k: sum(r[k] for r in records)
        for k in (
            "empty",
            "exact",
            "first",
            "repeated_trigram",
            "replacement",
            "non_nfc",
            "train_match",
            "capped",
        )
    }
    return records, dict(
        rows=len(records),
        prompts=len(cache),
        mean_word_f1=sum(r["word_f1"] for r in records) / len(records),
        **counts,
    )


def run(weights, out):
    torch.set_num_threads(2)
    model, tok, splits, digest, test_hash = verify(weights)
    test = splits["test"]
    sequences = encode_rows(test, tok, model.cfg.context)
    train = encode_rows(splits["train"], tok, model.cfg.context)
    metrics = compare(model, train, sequences)
    topics = {
        t: score(model, [seq for row, seq in zip(test, sequences) if row["topic"] == t])
        for t in sorted({r["topic"] for r in test})
    }
    records, summary = completions(
        model, tok, test, {key(r["text"]) for r in splits["train"]}
    )
    report = dict(
        weights=digest,
        test_sha256=test_hash,
        torch=str(torch.__version__),
        scores=metrics,
        topics=topics,
        completions=summary,
    )
    out.mkdir(parents=True, exist_ok=False)
    for name, data in [("summary", report), ("private", records)]:
        (out / (name + ".json")).write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    print(metrics, summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("weights", type=Path)
    parser.add_argument("out", type=Path)
    run(**vars(parser.parse_args()))
