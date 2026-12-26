"""Create a deterministic, single-source Nuer language-model benchmark."""

from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import unicodedata

from core.course_import import read_course

ROOT = Path(__file__).resolve().parents[1] / "data/nus"
SOURCE = ROOT / "raw/english_to_nuer.csv"
OUT = ROOT / "splits"
SEED = "dayom-nus-v1"


def key(text):
    text = unicodedata.normalize("NFC", text.casefold())
    return " ".join(
        "".join(
            c if c.isalnum() or unicodedata.category(c).startswith("M") else " "
            for c in text
        ).split()
    )


def family(title):
    return key(re.sub(r"\s*[-–—]\s*(exercise|example)s?\s*$", "", title, flags=re.I))


def shingles(text):
    return {text[i : i + 3] for i in range(len(text) - 2)} if len(text) >= 20 else set()


def build():
    digest = sha256(SOURCE.read_bytes()).hexdigest()
    if digest != (ROOT / "course.sha256").read_text().split()[0]:
        raise ValueError("Course checksum changed")
    groups = defaultdict(list)
    excluded = {}
    seen = {}
    for row in read_course(SOURCE):
        uid = f"elb-{row['topic_id']}-{row['item_number']}"
        text = unicodedata.normalize("NFC", row["nuer"].strip())
        k = key(text)
        if not k or k in seen:
            excluded[uid] = seen.get(k, "blank" if not text else "no lexical text")
            continue
        seen[k] = uid
        groups[family(row["lesson_title"])].append(
            dict(id=uid, text=text, english=row["english"], topic=row["topic_id"])
        )
    target = round(len(seen) * 0.05)
    splits = {name: [] for name in ("validation", "test", "train")}
    assigned = {}
    english = {}
    index = defaultdict(set)
    grams = {}
    for group in sorted(groups, key=lambda g: sha256((SEED + g).encode()).digest()):
        name = next(
            (
                s
                for s in splits
                if s != "train" and len(splits[s]) + len(groups[group]) <= target
            ),
            "train",
        )
        assigned[group] = name
        for row in groups[group]:
            uid = row["id"]
            en = key(row["english"])
            if en and english.get(en, name) != name:
                excluded[uid] = "shared English"
                continue
            tokens = shingles(key(row["text"]))
            candidates = {other for t in tokens for other in index[t]}
            if any(
                part != name
                and len(tokens & grams[other]) >= 0.85 * len(tokens | grams[other])
                for part, other in candidates
            ):
                excluded[uid] = "near duplicate"
                continue
            splits[name].append(row)
            english[en] = name
            grams[uid] = tokens
            for t in tokens:
                index[t].add((name, uid))
    return splits, dict(
        seed=SEED, source_sha256=digest, families=assigned, excluded=excluded
    )


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    splits, manifest = build()
    manifest["files"] = {}
    for name, rows in splits.items():
        data = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows).encode()
        (OUT / (name + ".jsonl")).write_bytes(data)
        manifest["files"][name] = dict(
            rows=len(rows),
            words=sum(len(r["text"].split()) for r in rows),
            sha256=sha256(data).hexdigest(),
        )
    (OUT / "manifest.json").write_bytes(
        (json.dumps(manifest, indent=2, ensure_ascii=False) + "\n").encode()
    )
    print(manifest["files"])
