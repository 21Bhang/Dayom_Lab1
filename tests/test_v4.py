from collections import Counter
import unittest

from benchmarks.dialogue_screen import cases
from core.v4_guard import check
from core.v4_pairs import examples, NAMES, PLACES, WORDS
from benchmarks.v4_score import score
from benchmarks.v4_shift import shift


class ConversationTest(unittest.TestCase):
    def test_split_counts(self):
        counts = Counter((s, r["kind"]) for s, r in examples())
        for kind in ("name", "place", "copy", "recall"):
            self.assertEqual(
                [counts[s, kind] for s in ("train", "validation", "test")],
                [528, 24, 24],
            )

    def test_group_separation_and_prior_screen(self):
        check(
            {
                s: [r for p, r in examples() if p == s]
                for s in ("train", "validation", "test")
            }
        )

    def test_rejects_changed_group_with_same_history(self):
        r = next(examples())[1]
        with self.assertRaisesRegex(ValueError, "Conversation overlap"):
            check({"train": [r], "test": [dict(r, group="changed")]})

    def test_prevents_old_prompt(self):
        with self.assertRaisesRegex(ValueError, "Prior overlap"):
            check({"train": [dict(group="old", turns=[cases()[0]["users"][0], "x"])]})

    def test_shift_still_contains_answer(self):
        train = {tuple(r["turns"][::2]) for s, r in examples() if s == "train"}
        for split, row in examples():
            if split == "test":
                users = shift(row)
                self.assertNotEqual(users, row["turns"][::2])
                self.assertNotIn(tuple(users), train)
                self.assertIn(row["turns"][-1], users[0])

    def test_balanced_targets(self):
        for kind, vocab in (("name", NAMES), ("copy", WORDS), ("recall", PLACES)):
            answers = [
                r["turns"][-1]
                for s, r in examples()
                if s == "test" and r["kind"] == kind
            ]
            self.assertCountEqual(answers, vocab)

    def test_no_credit_for_blocked_followup(self):
        row = dict(users=["a", "b"], target="x", outputs=[dict(text="", capped=False)])
        self.assertEqual(score([row]), dict(n=1, exact=0, empty=1, capped=0))

    def test_preserve_marks_allow_canonical_equivalence(self):
        rows = [
            dict(users=["a"], target="ä", outputs=[dict(text=s, capped=False)])
            for s in ("a", "a\u0308", "ä", "Ä")
        ]
        self.assertEqual(score(rows)["exact"], 2)

    def test_require_unique_speaker_names_and_places_ignoring_case(self):
        for pool in (NAMES, PLACES):
            self.assertEqual(len(pool), len({v.casefold() for v in pool}))

    def test_standard_frame_never_submits_reference_greetings(self):
        from benchmarks.v4_compare import standard
        from benchmarks.dialogue_run import converse

        for split, row in examples():
            if split != "test":
                continue
            users = standard(row)
            self.assertEqual(len(users), len(shift(row)))
            self.assertEqual(users, row["turns"][::2])
            if len(users) == 2:
                observed = []

                def respond(history):
                    observed.append(history)
                    return "generated", False

                converse(users, respond)
                self.assertEqual(observed, [[users[0]], [users[0], "generated", users[1]]])
