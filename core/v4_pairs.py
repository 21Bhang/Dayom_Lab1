"""Synthetic Nuer drills. All wording awaits speaker verification."""

NAMES = "Gatwech Nyamal Duop Nyadeng Bol Nyawil Gatdet Nyakim James Peter Simon John Mary Sarah David Paul Anna Daniel Michael Joseph Grace Rose Rachel Samuel".split()
PLACES = "Juba Nairobi Kakuma Malakal Akobo Nasir Wau Kampala Cairo London Paris Berlin Rome Oslo Madrid Tokyo Kigali Lagos Doha Dubai Accra Dakar Boston Sydney".split()
WORDS = "ŋu gɔaa ɣɔ̱k cäy ji̱n Ɣän ciöt puɔl ma̱n gua̱a̱r wec kä kuɔth lɔc bɛ̈n ja̱l wä nɛn thiecä nɛy tɛthlɔaac ɛpuu guur dhɔɔr".split()


def examples():
    for i, name in enumerate(NAMES):
        for j, place in enumerate(PLACES):
            delta = (j - i) % len(PLACES)
            split = {0: "test", 1: "validation"}.get(delta, "train")
            fact = f"{name} cieŋ kä {place}."
            question = f"{name} cieŋ ni nɛ?"
            intro = f"Malɛ! Ciötdä ɛ {name}. Ɣän cieŋ kä {place}."
            prompts = {
                "place": [f"{fact} {question}", place],
                "recall": [intro, "Malɛ!", "Ɣän cieŋ ni nɛ?", place],
                "name": [intro, "Malɛ!", "Ciötdä ɛ ŋu?", name],
                "copy": [f"{name} = {name}\n{WORDS[j]} =", WORDS[j]],
            }
            for kind, turns in prompts.items():
                yield split, dict(kind=kind, group=f"{i}-{j}", turns=turns)
