"""Keep whole words and reserve a position for the boundary token."""

from functools import lru_cache


def chunker(tokenizer, context):
    @lru_cache(maxsize=65536)
    def length(piece):
        return len(tokenizer.encode(piece))

    def split(text):
        words = []
        used = 0
        for word in text.split():
            cost = length((" " if words else "") + word)
            if used + cost >= context and words:
                yield " ".join(words)
                words, used, cost = [], 0, length(word)
            if cost >= context:
                raise ValueError(
                    "Single word exceeds context. Inspect source formatting"
                )
            used += cost
            words.append(word)
        if words:
            yield " ".join(words)

    return split
