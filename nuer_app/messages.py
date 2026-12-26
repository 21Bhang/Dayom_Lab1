ROLES = ("user", "assistant")
from .config import MAX_MESSAGES, MAX_TEXT
def clean(value):
    if not isinstance(value, str):
        raise ValueError("Text required")
    return value.strip()
