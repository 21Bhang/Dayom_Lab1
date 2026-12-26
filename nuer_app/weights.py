from gpt_io import load_weights
from studio_chat import VERSIONS
from .config import MODELS, ROOT
def location(name, root=ROOT):
    if name not in MODELS:
        raise ValueError("Unknown model")
    return root / "runs" / name / "best.pt"
