from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from core.corpus_chunks import chunker
from core.corpus_guard import Guard, frozen
from core.corpus_source import read_source
from core.prepare_expansion import prepare, Tokenizer, ROOT


class ExpansionTests(unittest.TestCase):
    def test_fields(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / "a.json"
            p.write_text(
                '{"data":[{"translation":{"en":"I","nus":"Ɣän"}}]}', encoding="utf8"
            )
            self.assertEqual(list(read_source(p)), ["Ɣän"])
            p = p.with_suffix(".csv")
            p.write_text("english,Nuer\nI,Ɣän\n", encoding="utf-8-sig")
            self.assertEqual(list(read_source(p)), ["Ɣän"])
            p = p.with_suffix(".jsonl")
            p.write_text('{"text":"ɛ"}\n', encoding="utf8")
            with self.assertRaises(ValueError):
                list(read_source(p))
            self.assertEqual(list(read_source(p, "text")), ["ɛ"])

    def test_exclusions(self):
        guard = Guard(["A B"], ["c d e f g h"])
        self.assertEqual(guard.reject("A b!"), "duplicate")
        self.assertEqual(guard.reject("C d E f G z"), "heldout")
        self.assertEqual(guard.reject("!"), "empty")

    def test_long_record(self):
        tok = Tokenizer.load(ROOT / "tokenizer.json")
        text = " ".join(["Ɣän", "ŋɛ", "i̱"] * 300)
        chunks = list(chunker(tok, 256)(text))
        self.assertEqual(" ".join(chunks), text)
        self.assertTrue(all(len(tok.encode(c)) <= 255 for c in chunks))

    def test_end_to_end(self):
        try:
            from core.expanded_data import load_extra
            from core.train_gpt import run
            from gpt_io import load_weights
        except ModuleNotFoundError as exc:
            if exc.name == "torch":
                self.skipTest("Install PyTorch")
            raise
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / "source.txt"
            sample = "Ɣän ŋɛ testfixture123"
            p.write_text(
                "\n".join([sample, sample, frozen("test")[0]]), encoding="utf8"
            )
            out = p.parent / "prepared"
            info = prepare([p], out)
            self.assertEqual(info["stats"]["accepted"], 1)
            self.assertEqual(info["stats"]["heldout"], 1)
            self.assertEqual(info["stats"]["duplicate"], 1)
            self.assertEqual(info["train_words"], 11992)
            from unittest.mock import patch

            with patch("core.train_gpt.corpus", return_value=[[258, 5, 258]]):
                result = run(p.parent / "trial", epochs=1, threads=1, expansion=out)
            self.assertEqual(result["train_rows"], 2)
            _, tok = load_weights(p.parent / "trial/best.pt")
            with (out / "extra.jsonl").open("ab") as f:
                f.write(b'{"text":"other text example"}\n')
            with self.assertRaises(ValueError):
                load_extra(out, tok, 256)

    def test_reject_expansion_output_in_an_existing_directory(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            p = root / "example.json"
            p.write_text(
                '[{"english":"Only","nus":"Ɣän ŋɛ fixture-001"}]', encoding="utf8"
            )
            self.assertRaises(FileExistsError, prepare, [p], root)
            self.assertTrue(p.exists())

    def test_duplicate_json_fields_cannot_silently_replace_nuer(self):
        with TemporaryDirectory() as tmp:
            for suffix in (".json", ".jsonl"):
                path = Path(tmp) / ("source" + suffix)
                for body in ('{"nus":"Ɣän","nus":"ŋ"}',
                             '{"row":{" Nus ":"ɛ","nus":"ɔ"}}'):
                    path.write_text(body, encoding="utf8")
                    with self.assertRaisesRegex(ValueError, "Duplicate JSON"):
                        list(read_source(path, "nus"))
                path.write_text('{"nus":"ɛ","nuer":"ɔ"}', encoding="utf8")
                self.assertEqual(list(read_source(path, "nus")), ["ɛ"])

    def test_partial_import_can_be_retried_without_leaving_private_rows(self):
        with TemporaryDirectory() as tmp:
            source = Path(tmp) / "input.jsonl"
            out = Path(tmp) / "expansion"
            row = '{"nus":"Ɣän ŋɛ testfixture123"}\n'
            source.write_text(row + "{", encoding="utf8")
            with self.assertRaises(ValueError):
                prepare([source], out)
            self.assertEqual(list(Path(tmp).iterdir()), [source])
            source.write_text(row, encoding="utf8")
            self.assertEqual(prepare([source], out)["stats"]["accepted"], 1)
            saved = (out / "extra.jsonl").read_bytes()
            with self.assertRaises(FileExistsError):
                prepare([source], out)
            self.assertEqual((out / "extra.jsonl").read_bytes(), saved)
