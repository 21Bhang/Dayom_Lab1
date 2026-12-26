"""Local defaults shared by inference and HTTP."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "nuer_app" / "web"
