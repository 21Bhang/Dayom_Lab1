"""Bridge between Dayom byte BPE, text batches and inference checkpoints."""

from codecs import getincrementaldecoder
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
import unicodedata

import torch

from model import GPTConfig, NuerGPT
from nuer_bpe import Tokenizer, SPECIAL

DATA = Path(__file__).resolve().parent / "data/nus"
BPE = DATA / "tokenizer.json"


def from_tokenizer(path=BPE, **dimensions):
    tokenizer = Tokenizer.load(path)
    return NuerGPT(GPTConfig(vocab_size=tokenizer.size, **dimensions)), tokenizer


def text_batch(tokenizer, texts, context=256):
    """Right-pad short rows. Causality keeps padding out of scored prefixes."""
    rows = []
    for text in texts:
        tokens = tokenizer.encode(unicodedata.normalize("NFC", text))
        if not 1 <= len(tokens) <= context:
            raise ValueError("Use nonempty passages within context")
        rows.append(tokens + [SPECIAL["end"]])
    if not rows:
        raise ValueError("Empty batch")
    shape = (len(rows), max(map(len, rows)) - 1)
    inputs = torch.full(shape, SPECIAL["end"], dtype=torch.long)
    targets = torch.full(shape, -100, dtype=torch.long)
    for i, row in enumerate(rows):
        inputs[i, : len(row) - 1] = torch.tensor(row[:-1])
        targets[i, : len(row) - 1] = torch.tensor(row[1:])
    return inputs, targets


def decode_generated(tokenizer, ids, *, final=True):
    """A sampled sequence may end mid-character or contain invalid UTF-8."""
    raw = b"".join(
        tokenizer.vocab[int(i)] for i in ids if int(i) not in SPECIAL.values()
    )
    # At a token cap, withhold only the unfinished byte prefix. Complete
    # characters (even a literal U+FFFD) and invalid bytes are still visible.
    decoder = getincrementaldecoder("utf-8")(errors="replace")
    return decoder.decode(raw, final=final)


def save_weights(path, model, tokenizer_path=BPE):
    if Tokenizer.load(tokenizer_path).size != model.cfg.vocab_size:
        raise ValueError("Vocabulary mismatch")
    payload = dict(
        config=asdict(model.cfg),
        weights=model.state_dict(),
        bpe_sha256=sha256(Path(tokenizer_path).read_bytes()).hexdigest(),
    )
    with Path(path).open("xb") as stream:
        torch.save(payload, stream)


def load_weights(path, tokenizer_path=BPE):
    payload = torch.load(path, map_location="cpu", weights_only=True)
    if payload["bpe_sha256"] != sha256(Path(tokenizer_path).read_bytes()).hexdigest():
        raise ValueError("Tokenizer checksum mismatch")
    model = NuerGPT(GPTConfig(**payload["config"]))
    tokenizer = Tokenizer.load(tokenizer_path)
    if model.cfg.vocab_size != tokenizer.size:
        raise ValueError("Vocabulary mismatch")
    model.load_state_dict(payload["weights"])
    return model.eval(), tokenizer
