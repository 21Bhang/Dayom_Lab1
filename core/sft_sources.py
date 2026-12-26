"""Read conversation candidates from the user's private bilingual exports."""

import json
import re
import unicodedata
from core.prepare_nuer import key


def clean(text):
    return " ".join(unicodedata.normalize("NFC", text).split())


def quoted(rows):
    for i, row in enumerate(rows):
        english = re.findall(r'"([^"]+)"', row["english"])
        parts = re.findall(r'"([^"]+)"', row["nus"].replace("“", '"').replace("”", '"'))
        if len(parts) != 2 or len(english) != 2:
            continue
        q, a = map(clean, parts)
        if (
            not english[0].endswith("?")
            or not q.endswith("?")
            or "?" in a
            or not 2 <= len(a.split()) <= 25
            or not key(q)
            or not key(a)
        ):
            continue
        yield dict(
            kind="quoted",
            source=f"stories:{i}",
            group="intent:" + key(english[0]),
            turns=[q, a],
        )


def phrasebook(rows):
    # Fixed positions apply only to this ordered bilingual edition.
    checks = {
        16: "Hello! How are you?",
        1661: "Shopkeeper",
        1966: "Could you repeat",
        1981: "I don't know",
        2520: "What do you want?",
        2541: "He is our teacher",
    }
    if any(not rows[i]["english"].startswith(s) for i, s in checks.items()):
        raise ValueError("Unexpected phrasebook edition")
    for i in [16, 18, 43, 45, 47, 49, 51, *range(2520, 2542, 2)]:
        yield dict(
            kind="adjacent",
            source=f"book:{i}",
            group=f"book:{i}",
            turns=[clean(r["nus"]) for r in rows[i : i + 2]],
        )
    for i in range(1662, 1678, 4):
        turns = [clean(row["nus"].split(":", 1)[1]) for row in rows[i : i + 4]]
        yield dict(kind="shop", source=f"book:{i}", group="shop", turns=turns)


def read_pairs(path):
    rows = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(rows, list) or not all(
        isinstance(r.get("nus"), str) and isinstance(r.get("english"), str)
        for r in rows
    ):
        raise ValueError("Expected English and nus fields")
    return rows
