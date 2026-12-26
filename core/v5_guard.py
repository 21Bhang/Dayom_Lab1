"""Keep complete scenes together and block reserved prompts."""

from benchmarks.dialogue_screen import cases, screen
from core.prepare_nuer import key
from core.train_sft import read_split


def audit(parts, v4_data):
    groups, users = {}, {}
    for name, rows in parts.items():
        for row in rows:
            if groups.setdefault(row["group"], name) != name:
                raise ValueError("Shared scene")
            for t in row["turns"][::2]:
                if users.setdefault(key(t), name) != name:
                    raise ValueError("Shared user turn")
    for name in ("train", "validation", "test"):
        for row in read_split(v4_data, name):
            for t in row["turns"][::2]:
                owner = users.get(key(t))
                if owner and (owner != "train" or name != "train"):
                    raise ValueError("Prior split collision")
    screen(cases(), {t for r in parts["train"] for t in r["turns"]})
