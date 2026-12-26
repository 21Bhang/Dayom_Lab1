"""Zero-based, stop-exclusive ranges in the original phrasebook edition."""

from core.sft_sources import clean

# Each span starts at a new exchange. Never pair neighboring scenes.
SCENES = [
    ("city", 1649, 1661),
    ("shoes", 1661, 1679),
    ("clothing", 1679, 1695),
    ("television", 1695, 1707),
    ("phone", 1708, 1718),
    ("hotel", 1743, 1769),
    ("bill", 1777, 1779),
    ("family", 2224, 2230),
]


def extract(book, scene, start, end):
    if end <= start or (end - start) % 2 or end > len(book):
        raise ValueError("Incomplete exchange")
    turns = []
    for i in range(start, end):
        raw = book[i]["nus"]
        if scene != "city":
            if i == 1750:
                raw = raw.removeprefix("Lät;")
            else:
                raw = raw.partition(":")[2] if ":" in raw else raw
        text = clean(raw)
        if not text or "�" in text:
            raise ValueError("Missing source turn")
        turns.append(text)
    for offset in range(0, len(turns), 4):
        chunk = turns[offset : offset + 4]
        yield dict(
            kind="scene",
            group=scene,
            source=f"book:{start + offset}:{start + offset + len(chunk)}",
            turns=chunk,
        )
