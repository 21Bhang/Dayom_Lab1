"""Optional weak supervision. These tasks have not been reviewed by speakers."""

from collections import Counter, defaultdict
import unicodedata

from core.prepare_nuer import key
from core.sft_sources import clean


def followups(row, book, repeat_index=1966):
    question, answer = row["turns"]
    repeat = clean(book[repeat_index]["nus"])
    yield {
        **row,
        "kind": "synthetic_repeat",
        "turns": [question, answer, repeat, answer],
    }
    if len(question.split()) >= 3:
        partial = " ".join(question.split()[:2]) + " …"
        yield {
            **row,
            "kind": "synthetic_clarify",
            "turns": [partial, repeat, question, answer],
        }


def spelling(rows, limit=500):
    # Only keep unambiguous restorations within the provided vocabulary.
    forms = defaultdict(Counter)
    for row in rows:
        for word in clean(row["nus"]).lower().split():
            if not 4 <= len(word) <= 16 or not all(
                c.isalpha() or unicodedata.combining(c) for c in word
            ):
                continue
            plain = "".join(
                c
                for c in unicodedata.normalize("NFD", word)
                if not unicodedata.combining(c)
            )
            forms[plain][word] += 1
    options = []
    for plain, hits in forms.items():
        if len(hits) == 1 and plain not in hits:
            word, count = hits.most_common(1)[0]
            if count >= 2:
                options.append((-count, plain, word))
    for _, plain, word in sorted(options)[:limit]:
        yield dict(
            kind="synthetic_spelling",
            source="lexicon:" + plain,
            group="word:" + key(plain),
            turns=["ABC → ABC\n" + plain + " →", word],
        )


def practice(book):
    for i in (1, 2, 3, 4, 7, 8, 9, 11):
        greeting = clean(book[i]["nus"])
        yield dict(
            kind="synthetic_greeting",
            source=f"book:{i}",
            group=f"greeting:{i}",
            turns=[greeting, greeting],
        )
    for i in range(2542, 2549):
        yield dict(
            kind="synthetic_unknown",
            source=f"book:{i}",
            group="unspecified",
            turns=[clean(book[i]["nus"]), clean(book[1981]["nus"])],
        )
