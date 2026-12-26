"""Create independently ordered, masked comparisons for fluent readers."""

import csv
import json
import random
from pathlib import Path
from sys import argv


def transcript(row):
    lines = []
    for user, answer in zip(row["users"], row["outputs"]):
        lines.extend(["User > " + user, "Reply > " + answer["text"]])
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
    pairs = list(zip(*records, strict=True))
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
            for n, pair in enumerate(pairs):
                if pair[0]["users"] != pair[1]["users"]:
                    raise ValueError("Mismatched inputs")
                side = rng.randrange(2)
                uid = f"{reader}{n + 1:03}"
                keys[uid] = dict(source=pair[0]["source"], left=("v4", "v5")[side])
                writer.writerow(
                    [uid, transcript(pair[side]), transcript(pair[1 - side])] + [""] * 7
                )
    (out / "private-key.json").write_text(json.dumps(keys, indent=2))


if __name__ == "__main__":
    prepare(*map(Path, argv[1:]))
