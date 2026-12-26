"""Encode alternating turns. Loss applies to reply content and its end ID."""

import unicodedata

from nuer_bpe import SPECIAL


def encode(tokenizer, turns, context, prompt=False):
    if not turns or len(turns) % 2 != int(prompt):
        raise ValueError("Expected alternating user and assistant turns")
    ids, labels = [], []
    for i, text in enumerate(turns):
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Empty turn")
        role = "assistant" if i % 2 else "user"
        body = tokenizer.encode(unicodedata.normalize("NFC", text.strip())) + [
            SPECIAL["end"]
        ]
        ids.extend([SPECIAL[role], *body])
        labels.append(-100)
        labels.extend(body if i % 2 else [-100] * len(body))
    if prompt:
        ids.append(SPECIAL["assistant"])
        if len(ids) > context:
            raise ValueError("Prompt exceeds context")
        return ids
    if len(ids) - 1 > context:
        raise ValueError("Conversation exceeds context")
    return ids[:-1], labels[1:]


def batches(examples, batch_size, seed=None):
    import torch
    import random

    order = list(examples)
    rng = random.Random(seed)
    if seed is not None:
        rng.shuffle(order)
    order.sort(key=lambda pair: len(pair[0]))
    groups = [order[i : i + batch_size] for i in range(0, len(order), batch_size)]
    if seed is not None:
        rng.shuffle(groups)
    for group in groups:
        x, y = zip(*group)
        pad = torch.nn.utils.rnn.pad_sequence
        yield (
            pad(
                [torch.tensor(t) for t in x],
                batch_first=True,
                padding_value=SPECIAL["end"],
            ),
            pad([torch.tensor(t) for t in y], batch_first=True, padding_value=-100),
        )
