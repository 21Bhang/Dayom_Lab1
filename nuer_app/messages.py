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
