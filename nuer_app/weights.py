from gpt_io import load_weights
from studio_chat import VERSIONS
from .config import MODELS, ROOT


def location(name, root=ROOT):
    if name not in MODELS:
        raise ValueError("Unknown model")
    return root / "runs" / name / "best.pt"


from hashlib import file_digest


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def require(path):
    if not path.is_file():
        raise FileNotFoundError(f"Install the private checkpoint at {path}")
    return path


def verify(name, root=ROOT):
    path = require(location(name, root))
    if digest(path) != VERSIONS[name]:
        raise ValueError("Wrong weights for " + name)
    return path


def load(name, root=ROOT):
    return load_weights(verify(name, root))


def describe(name, model):
    return dict(
        id=name,
        context=model.cfg.context,
        parameters=model.parameter_count(),
        experimental=True,
    )


def load_all(root=ROOT):
    return {name: load(name, root) for name in MODELS}
