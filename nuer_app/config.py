"""Local defaults shared by inference and HTTP."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "nuer_app" / "web"
HOST = "127.0.0.1"
PORT = 8787
MAX_BYTES = 65536
MAX_MESSAGES = 31
MAX_TEXT = 1200
DEFAULT_LIMIT = 48
MODELS = ("v4", "v5")


def port(value):
    if type(value) is not int or not 0 <= value <= 65535:
        raise ValueError("Invalid port")
    return value
