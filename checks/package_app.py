from pathlib import Path
from zipfile import ZipFile
from nuer_app.config import ROOT
from nuer_app.weights import verify

CORE = [
    "model.py",
    "gpt_io.py",
    "nuer_bpe.py",
    "sft_format.py",
    "studio_chat.py",
    "chat_sft.py",
]
SUPPORT = ["requirements-gpt.txt", "data/nus/tokenizer.json"]
BACK = [
    "nuer_app/" + s + ".py"
    for s in "config messages options context weights decode service routes http main".split()
]
WEB = [
    "nuer_app/web/" + s
    for s in "app.js api.js composer.js export.js preferences.js render.js state.js index.html style.css".split()
]
GUIDES = ["NUER_CHAT.md", "nuer_app/API.md"]


def files():
    return (
        CORE
        + SUPPORT
        + BACK
        + WEB
        + GUIDES
        + [str(verify(n).relative_to(ROOT).as_posix()) for n in ("v4", "v5")]
    )


def source(name):
    relative = Path(name)
    if relative.anchor or ".." in relative.parts:
        raise ValueError("Missing or unsafe input")
    path = ROOT / relative
    if path.resolve() != path or not path.is_file():
        raise ValueError("Missing or unsafe input")
    return path


def build(out):
    sources = [(source(n), n) for n in files()]
    with ZipFile(out, "x", 8) as z:
        for path, name in sources:
            z.write(path, name)
        if z.testzip() is not None:
            raise ValueError("Archive failed verification")


if __name__ == "__main__":
    build(ROOT / "runs/Dayom_Nuer_App.zip")
