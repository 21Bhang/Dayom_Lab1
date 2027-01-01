"""Create independently ordered, masked comparisons for fluent readers."""

import csv
import json
import random
from pathlib import Path
from sys import argv


def transcript(row):
    lines = []
    users = row["users"]
    replies = [answer["text"] for answer in row["outputs"]]
    if not 1 <= len(replies) <= len(users) or any(not t.strip() for t in replies[:-1]):
        raise ValueError("Invalid reply sequence")
    if len(replies) < len(users) and replies[-1].strip():
        raise ValueError("Missing follow-up after a nonempty reply")
    for i, user in enumerate(users):
        answer = "[blocked]"
        if i < len(replies):
            answer = replies[i] if replies[i].strip() else "[empty]"
        lines.extend(["User > " + user, "Reply > " + answer])
    return "\n".join(lines)


def prepare(folder, out):
    records = [
        [
            r
            for r in json.loads((folder / (v + ".json")).read_bytes())["records"]
            if r["kind"] in ("scene", "quoted")
        ]
        for v in ("v4", "v5")
    ]
    pairs = []
    for left, right in zip(*records, strict=True):
        if any(left[k] != right[k] for k in ("users", "source", "kind")):
            raise ValueError("Mismatched inputs")
        pairs.append((left["source"], (transcript(left), transcript(right))))
    if not pairs:
        raise ValueError("No comparisons to review")
    out.mkdir(parents=True, exist_ok=False)
    keys = {}
    for reader in ("A", "B"):
        rng = random.Random(reader)
        rng.shuffle(pairs)
        with (out / (reader + ".csv")).open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(
                [
                    "id",
                    "left",
                    "right",
                    "prompt_valid",
                    "preferred",
                    "naturalness_left",
                    "naturalness_right",
                    "meaning_left",
                    "meaning_right",
                    "notes",
                ]
            )
            for n, (source, pair) in enumerate(pairs):
                side = rng.randrange(2)
                uid = f"{reader}{n + 1:03}"
                keys[uid] = dict(source=source, left=("v4", "v5")[side])
                writer.writerow(
                    [uid, pair[side], pair[1 - side]] + [""] * 7
                )
    (out / "private-key.json").write_text(json.dumps(keys, indent=2))


if __name__ == "__main__":
    prepare(*map(Path, argv[1:]))
