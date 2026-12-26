"""Reference agreement and observable generation failures."""
from collections import Counter
import unicodedata

from core.prepare_nuer import key


def normalize(s):
    return " ".join(unicodedata.normalize("NFC", s).split())


def check(prompt, generated, reference, training):
    words = normalize(generated).split()
    gold = normalize(reference).split()
    if not gold:
        raise ValueError("Missing reference")
    common = sum((Counter(words) & Counter(gold)).values())
    triples = list(zip(words, words[1:], words[2:]))
    return dict(empty=not words, exact=words == gold, first=words[:1] == gold[:1],
                word_f1=2 * common / (len(words) + len(gold)),
                repeated_trigram=len(set(triples)) < len(triples),
                replacement="\ufffd" in generated,
                non_nfc=not unicodedata.is_normalized("NFC", generated),
                train_match=bool(words) and key(prompt + generated) in training)
