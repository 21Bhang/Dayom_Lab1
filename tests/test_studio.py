import http.client
import json
from pathlib import Path
import tempfile
import threading
import unittest

from studio_chat import Chats
from studio_feedback import submit, export, FIELDS
from studio_server import server


def respond(version, turns):
    return version + " " + turns[-1], False


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.chats = Chats(respond)
        self.first = self.chats.send("blind", "Malɛ!")
        self.uid = self.first["id"]
        self.data = dict(
            id=self.uid,
            consent=True,
            choice="B",
            correction="Ɣän",
            ratings=[dict.fromkeys(FIELDS, 4), dict.fromkeys(FIELDS, 3)],
        )
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = Path(temp.name) / "reviews.sqlite3"

    def test_separate_histories(self):
        second = self.chats.send("blind", "ɛŋu?", self.uid)
        self.assertEqual(set(second), {"id", "outputs"})
        item = self.chats.get(second["id"])
        self.assertEqual(sorted(item["order"]), ["v4", "v5"])
        for version, h in zip(item["order"], item["histories"]):
            self.assertEqual(
                h, ["Malɛ!", version + " Malɛ!", "ɛŋu?", version + " ɛŋu?"]
            )

    def test_mode_change(self):
        with self.assertRaises(ValueError):
            self.chats.send("v4", "x", self.uid)

    def test_expired(self):
        self.chats.items.clear()
        with self.assertRaises(ValueError):
            submit(self.chats, self.data, self.db)

    def test_opt_in(self):
        for update in (
            dict(consent=1),
            dict(choice="v5"),
            dict(ratings=[]),
            dict(ratings=[dict.fromkeys(FIELDS, 6)] * 2),
        ):
            with self.assertRaises(ValueError):
                submit(self.chats, {**self.data, **update}, self.db)
        self.assertFalse(self.db.exists())

    def test_export(self):
        submit(self.chats, self.data, self.db)
        with self.assertRaises(ValueError):
            submit(self.chats, self.data, self.db)
        dest = self.db.with_suffix(".jsonl")
        export(dest, self.db)
        row = json.loads(dest.read_bytes())
        self.assertEqual(row["correction"], "Ɣän")
        self.assertEqual(row["order"], self.chats.get(self.uid)["order"])
        with self.assertRaises(FileExistsError):
            export(dest, self.db)

    def test_single(self):
        item = self.chats.send("v5", "ŋ")
        submit(
            self.chats,
            dict(self.data, id=item["id"], ratings=self.data["ratings"][:1]),
            self.db,
        )
        self.assertTrue(self.db.exists())

    def test_origin_and_file_boundary(self):
        with server(respond, 0) as app:
            threading.Thread(target=app.serve_forever, daemon=True).start()
            try:
                for method, path, status in [
                    ("GET", "/", 200),
                    ("GET", "/runs/v4/best.pt", 404),
                    ("GET", "/../studio_server.py", 404),
                    ("POST", "/clear", 403),
                ]:
                    conn = http.client.HTTPConnection(app.host, timeout=3)
                    conn.request(
                        method,
                        path,
                        headers={
                            "Origin": "https://example.com",
                            "Content-Type": "application/json",
                        },
                    )
                    result = conn.getresponse()
                    result.read()
                    conn.close()
                    self.assertEqual(result.status, status)
            finally:
                app.shutdown()

    def test_keep_blind_outputs_free_of_model_metadata(self):
        for output in self.first["outputs"]:
            self.assertNotIn("model", output)
            self.assertNotIn("version", output)

    def test_failed_export_removes_partial_file_and_preserves_existing_files(self):
        from contextlib import closing
        import sqlite3

        submit(self.chats, self.data, self.db)
        with closing(sqlite3.connect(self.db)) as conn, conn:
            conn.execute("INSERT INTO reviews(id,body) VALUES ('bad','{')")
        dest = self.db.with_suffix(".jsonl")
        with self.assertRaises(json.JSONDecodeError):
            export(dest, self.db)
        self.assertFalse(dest.exists())
        dest.write_bytes(b"existing")
        with self.assertRaises(FileExistsError):
            export(dest, self.db)
        self.assertEqual(dest.read_bytes(), b"existing")

    def test_canonical_nuer_reaches_both_models_and_history(self):
        text = " Ɣa\u0308n\ni\u0331 ŋɔ "
        result = self.chats.send("blind", text)
        for history in self.chats.get(result["id"])["histories"]:
            self.assertEqual(history[0], "Ɣän\ni̱ ŋɔ")
            self.assertTrue(history[1].endswith(history[0]))
        self.chats.send("v5", "a\u0308" * 800)
        with self.assertRaises(ValueError):
            self.chats.send("v5", "ä" * 801)

    def test_invalid_prompt_never_reaches_inference(self):
        chats = Chats(lambda *_: self.fail("unexpected inference"))
        for text in ("ŋ\x00", "\x0bä", "\ud800"):
            with self.assertRaises(ValueError):
                chats.send("blind", text)
        self.assertFalse(chats.items)

    def test_pilot_http_refuses_ambiguous_consent_and_malformed_bodies(self):
        with server(respond, 0) as app:
            app.pilot.db = self.db
            threading.Thread(target=app.serve_forever, daemon=True).start()

            def start(extra, mime="application/json", length=None):
                body = ('{"action":"start","code":"P01",' + extra + ',"consent":true}').encode()
                conn = http.client.HTTPConnection(app.host, timeout=3)
                try:
                    conn.request("POST", "/pilot-api", body, {
                        "Content-Type": mime, "Origin": "http://" + app.host,
                        "Content-Length": length or str(len(body)),
                    })
                    result = conn.getresponse()
                    result.read()
                    return result.status
                finally:
                    conn.close()

            try:
                for field in ('"consent":false', '"meta":{"a":1,"a":2}',
                              '"n":NaN', '"n":Infinity', '"n":1e999'):
                    self.assertEqual(start(field), 400)
                self.assertEqual(start('"x":1', length="+3"), 400)
                self.assertEqual(start('"x":1', "application/json; charset=utf-16"), 403)
                self.assertIsNone(app.pilot.token)
                self.assertEqual(start('"x":"ŋ"', "application/json; charset=UTF-8"), 200)
            finally:
                app.shutdown()
