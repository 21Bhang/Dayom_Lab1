"""Descriptive results only. No linguistic ratings are inferred."""

from collections import Counter, defaultdict
from pathlib import Path
import argparse
import json
import unicodedata

from benchmarks.benchmark_screen import frozen_digest, read_cases
from core.corpus_guard import frozen
from core.prepare_nuer import key


def flags(row, seen):
    output = unicodedata.normalize("NFC", row["output"]).strip()
    words = key(output).split()
    triples = list(zip(words, words[1:], words[2:]))
    stats = Counter(
        cases=1,
        empty=int(not output),
        capped=int(row["capped"]),
        no_letters=int(not any(c.isalpha() for c in output)),
        punctuation_only=int(
            bool(output)
            and all(
                unicodedata.category(c).startswith("P") or c.isspace() for c in output
            )
        ),
        repeated=int(len(set(triples)) < len(triples)),
        replacement=int("\ufffd" in output),
        train_suffix=int(bool(words) and key(output) in seen),
    )
    target = row["target"]
    if row["group"] == "spelling":
        stats.update(
            copy_first=int(bool(output) and target == output.split()[0]),
            copy_exact=int(output == target),
        )
    elif target:
        stats.update(answerable=1, anchor=int(key(target) in words))
    return stats


def summarize(rows, seen):
    totals = Counter()
    groups = defaultdict(Counter)
    pairs = defaultdict(list)
    for row in rows:
        counts = flags(row, seen)
        groups[row["group"]].update(counts)
        totals.update(counts)
        if row["pair"]:
            pairs[row["pair"]].append(unicodedata.normalize("NFC", row["output"]).strip())
    if any(len(pair) != 2 for pair in pairs.values()):
        raise ValueError("Expected two outputs per variation pair")
    return dict(
        total=totals,
        groups=dict(groups),
        pairs=len(pairs),
        identical_pairs=sum(a == b for a, b in pairs.values()),
        identical_nonempty_pairs=sum(bool(a) and a == b for a, b in pairs.values()),
        one_empty=sum(bool(a) != bool(b) for a, b in pairs.values()),
        both_empty=sum(not a and not b for a, b in pairs.values()),
    )


def answers(folder):
    data = json.loads((folder / "answers.json").read_bytes())
    actual = data["rows"]
    if (
        data["cases"] != frozen_digest()
        or [
            {k: v for k, v in row.items() if k not in ("output", "capped")}
            for row in actual
        ]
        != read_cases()
    ):
        raise ValueError("Answers do not match the frozen cases")
    for row in actual:
        if not isinstance(row.get("output"), str) or type(row.get("capped")) is not bool:
            raise ValueError("Invalid generated output or token cap flag")
    return actual


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("expansion", type=Path)
    args = parser.parse_args()
    seen = {key(t) for t in frozen("train")}
    with (args.expansion / "extra.jsonl").open(encoding="utf-8") as f:
        seen.update(key(json.loads(line)["text"]) for line in f)
    print(json.dumps(summarize(answers(args.folder), seen), indent=2))
