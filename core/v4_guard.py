"""Protect the previous benchmark and partition complete conversations."""

from benchmarks.dialogue_screen import cases, screen
from core.prepare_nuer import key


def check(parts):
    groups, prompts = {}, {}
    for split, rows in parts.items():
        for row in rows:
            prompt = tuple(map(key, row["turns"][:-1]))
            if groups.setdefault(row["group"], split) != split:
                raise ValueError("Group overlap")
            if prompts.setdefault(prompt, split) != split:
                raise ValueError("Conversation overlap")
    screen(
        cases(), {t for rows in parts.values() for row in rows for t in row["turns"]}
    )
