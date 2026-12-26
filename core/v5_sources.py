"""Only accept exact re-extractions of dialogue from the bound v3 sources."""

import json

from benchmarks.dialogue_screen import digest
from core.sft_sources import read_pairs, quoted, phrasebook
from core.train_sft import read_split
from core.v5_scenes import SCENES, extract


def collect(stories, book, original):
    manifest = json.loads((original / "manifest.json").read_bytes())
    if [digest(stories), digest(book)] != manifest["sources"]:
        raise ValueError("Unexpected source edition")
    rows = read_pairs(book)
    index = {r["source"]: r for r in quoted(read_pairs(stories))}
    index.update({r["source"]: r for r in phrasebook(rows)})
    parts = {}
    for name in ("train", "validation", "test"):
        parts[name] = []
        for r in read_split(original, name):
            if r["kind"] not in {"quoted", "adjacent"}:
                continue
            if r != index.get(r["source"]):
                raise ValueError("Source mismatch")
            parts[name].append(r)
    for scene, start, end in SCENES:
        name = "test" if scene == "hotel" else "train"
        parts[name].extend(extract(rows, scene, start, end))
    return parts
