"""In-memory conversation branches for a single local review station."""

from collections import OrderedDict
from hashlib import sha256
from pathlib import Path
import secrets
from unicodedata import category, normalize

from chat_sft import reply
from gpt_io import load_weights
from sft_format import encode

ROOT = Path(__file__).resolve().parent
VERSIONS = {
    "v4": "e446cf665a6fc951a0c0622c15753043949fb3a7196a98d28356d53990380ef7",
    "v5": "b68a1a9bf45a944d1c0636598ddd036f6ca68cc4ccb080b7bb7175649b1c0e31",
}


def models():
    import torch

    torch.set_num_threads(2)
    loaded = {}
    for version, digest in VERSIONS.items():
        path = ROOT / "runs" / version / "best.pt"
        if sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError("Unexpected checkpoint for " + version)
        loaded[version] = load_weights(path)

    def respond(version, turns):
        model, tok = loaded[version]
        encode(tok, turns, model.cfg.context - 48, prompt=True)
        return reply(model, tok, turns)

    return respond


class Chats:
    def __init__(self, respond):
        self.respond = respond
        self.items = OrderedDict()

    def get(self, uid):
        if not isinstance(uid, str) or uid not in self.items:
            raise ValueError("Conversation expired. Start a new chat.")
        return self.items[uid]

    def send(self, mode, text, parent=None, *, blind_order=None):
        if not isinstance(text, str) or mode not in ("blind", "v4", "v5"):
            raise ValueError("Choose a model and enter 1–800 characters.")
        if any(category(c) in ("Cc", "Cs") and c not in "\r\n\t" for c in text):
            raise ValueError("Unsupported character in message.")
        text = normalize("NFC", text.strip())
        if not 1 <= len(text) <= 800:
            raise ValueError("Choose a model and enter 1–800 characters.")
        if parent is None:
            order = (
                [mode]
                if mode != "blind"
                else blind_order or secrets.choice([["v4", "v5"], ["v5", "v4"]])
            )
            histories = [[] for _ in order]
        else:
            old = self.get(parent)
            if old["mode"] != mode or any(not h[-1] for h in old["histories"]):
                raise ValueError("Start a new chat.")
            order, histories = old["order"], old["histories"]
        outputs, updated = [], []
        for version, history in zip(order, histories):
            turns = history + [text]
            try:
                answer, capped = self.respond(version, turns)
            except ValueError as exc:
                raise ValueError(
                    "Context full. Shorten the message or start a new chat."
                ) from exc
            outputs.append(dict(text=answer, capped=capped))
            updated.append(turns + [answer])
        uid = secrets.token_hex(16)
        self.items[uid] = dict(
            mode=mode, order=order, histories=updated, outputs=outputs
        )
        if len(self.items) > 256:
            self.items.popitem(last=False)
        return dict(id=uid, outputs=outputs)
