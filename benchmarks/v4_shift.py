"""Change the frame but preserve each held-out entity pair and answer."""

from core.v4_pairs import NAMES, PLACES, WORDS


def shift(row):
    i, j = map(int, row["group"].split("-"))
    name, place = NAMES[i], PLACES[j]
    first = f"Ciötdä ɛ {name}. Ɣän cieŋ kä {place}."
    users = {
        "place": [f"Malɛ! {name} cieŋ kä {place}. {name} cieŋ ni nɛ?"],
        "name": [first, "Ciötdä ɛ ŋu?"],
        "recall": [first, "Ɣän cieŋ ni nɛ?"],
        "copy": [f"{name} : {name}\n{WORDS[j]} :"],
    }
    return users[row["kind"]]
