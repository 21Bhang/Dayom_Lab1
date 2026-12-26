"""Private descriptive metrics for frozen, role-aware v3 conversations."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from benchmarks.completion_checks import normalize
from benchmarks.dialogue_screen import cases, digest, LOCK
from core.prepare_nuer import key
from core.train_sft import read_split


def verified(folder):
    payload = json.loads((folder / "answers.json").read_bytes())
    rows = payload["rows"]
    if (
        payload["cases"] != LOCK
        or [{k: v for k, v in r.items() if k != "replies"} for r in rows] != cases()
    ):
        raise ValueError("Transcript metadata mismatch")
    for r in rows:
        replies = r["replies"]
        if not 1 <= len(replies) <= len(r["users"]) or any(
            not a["text"].strip() for a in replies[:-1]
        ):
            raise ValueError("Invalid history")
        if len(replies) < len(r["users"]) and replies[-1]["text"].strip():
            raise ValueError("Missing follow-up")
    return payload


def response_stats(replies, known):
    texts = [normalize(a["text"]) for a in replies]
    keys = [key(t) for t in texts]
    repeated = 0
    for k in keys:
        w = k.split()
        triples = list(zip(w, w[1:], w[2:]))
        repeated += len(set(triples)) < len(triples)
    return dict(
        replies=len(texts),
        empty=texts.count(""),
        distinct=len(set(texts) - {""}),
        capped=sum(a["capped"] for a in replies),
        repeated_trigram=repeated,
        training_match=sum(bool(k) and k in known for k in keys),
        replacement=sum("�" in t for t in texts),
    )


def summarize(rows, known):
    tasks = defaultdict(Counter)
    pairs = defaultdict(list)
    finals = []
    replies = []
    for row in rows:
        answers = row["replies"]
        replies.extend(answers)
        stat = tasks[row["task"]]
        stat["cases"] += 1
        if len(answers) < len(row["users"]):
            stat["blocked"] += 1
            continue
        finals.append(answers[-1])
        text = normalize(answers[-1]["text"])
        target = normalize(row["target"])
        if len(answers) > 1:
            stat["same_reply"] += int(
                bool(text) and text == normalize(answers[0]["text"])
            )
        if row["task"] in ("mention", "recall", "copy"):
            stat["target_word"] += int(key(target) in key(text).split())
        if row["task"] == "copy":
            stat["exact_copy"] += int(text == target)
        if row["pair"]:
            pairs[row["pair"]].append(text)
    return dict(
        all_turns=response_stats(replies, known),
        final=response_stats(finals, known),
        tasks=dict(tasks),
        variant_pairs=len(pairs),
        same_nonempty_pairs=sum(bool(a) and a == b for a, b in pairs.values()),
        most_common=Counter(normalize(r["text"]) for r in replies).most_common(5),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("dialogue", type=Path)
    args = parser.parse_args()
    payload = verified(args.folder)
    if payload["data"] != digest(args.dialogue / "manifest.json"):
        raise ValueError("Wrong SFT split")
    known = {
        key(t) for r in read_split(args.dialogue, "train") for t in r["turns"][1::2]
    }
    result = summarize(payload["rows"], known)
    print(json.dumps(result, ensure_ascii=False, indent=2))
