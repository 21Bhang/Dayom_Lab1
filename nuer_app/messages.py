ROLES = ("user", "assistant")
from .config import MAX_MESSAGES, MAX_TEXT


def clean(value):
    if not isinstance(value, str):
        raise ValueError("Text required")
    return value.strip()


from unicodedata import normalize


def canonical(value):
    return normalize("NFC", clean(value))


def bounded(text):
    if not 1 <= len(text) <= MAX_TEXT:
        raise ValueError("Use 1–1200 characters per turn.")
    return text


def content(value):
    text = bounded(canonical(value))
    text.encode("utf8")
    if any(ord(c) < 32 and c not in "\t\r\n" for c in text):
        raise ValueError("Unsupported control character")
    return text


def message(row):
    if not isinstance(row, dict) or set(row) != {"role", "content"}:
        raise ValueError("Expected role and content")
    return row["role"], content(row["content"])


def at(row, index):
    role, text = message(row)
    if role != ROLES[index % 2]:
        raise ValueError("Alternate user and assistant messages")
    return text


def conversation(rows):
    if not isinstance(rows, list) or len(rows) % 2 != 1:
        raise ValueError("End with a user message")
    return [at(row, i) for i, row in enumerate(rows)]


def parse(rows):
    if isinstance(rows, list) and len(rows) > MAX_MESSAGES:
        raise ValueError("Send at most 31 messages")
    return conversation(rows)
