from pathlib import Path
import tempfile
import unittest
from pilot_session import Pilot
from pilot_store import records, withdraw
from studio_feedback import FIELDS


class PilotTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name) / "data.db"
        self.p = Pilot(lambda v, turns: ("Malɛ", False), self.db)
        self.s = self.p.start("P01", True)

    def act(self, action, **args):
        return self.p.handle(
            dict(
                action=action, task=self.s["task"]["id"], token=self.s["token"], **args
            )
        )

    def test_opt_in(self):
        with self.assertRaises(ValueError):
            self.p.start("P01", 1)
        self.assertFalse(self.db.exists())

    def test_resumption(self):
        self.act("send", text="secret")
        self.act("skip")
        self.assertNotIn("secret", str(records(self.db)))
        self.assertEqual(self.p.start("P01", True)["remaining"], 9)
        with self.assertRaises(ValueError):
            self.act("skip")

    def test_cannot_rate_early(self):
        with self.assertRaises(ValueError):
            self.act("rate", id=None)

    def test_blind_visit(self):
        while not self.s.get("finished"):
            for _ in range(2 if self.s["task"]["follow"] else 1):
                answer = self.act("send", text="Ɣän")
                self.assertNotIn("order", answer)
            self.s = self.act(
                "rate",
                id=answer["id"],
                choice="A",
                consent=True,
                ratings=[dict.fromkeys(FIELDS, 3)] * 2,
            )
        rows = records(self.db)
        self.assertEqual(len(rows), 10)
        self.assertEqual(sum(r["order"][0] == "v4" for r in rows), 5)
        self.assertFalse(self.p.chats.items)
        self.assertEqual(withdraw("P01", self.db), 10)
        self.assertFalse(records(self.db))

    def test_prevent_recording_a_task_with_the_wrong_session_token(self):
        self.assertRaises(
            ValueError,
            self.p.handle,
            dict(action="skip", task=self.s["task"]["id"], token="invalid"),
        )
        self.assertFalse(self.db.exists())

    def test_unbalanced_history_cannot_replace_active_visit(self):
        from pilot_plan import TASKS, VERSION
        from pilot_store import save

        for task in TASKS[:6]:
            save(dict(code="P02", task=task["id"], version=VERSION,
                      status="skip", order=["v4", "v5"]), self.db)
        with self.assertRaisesRegex(ValueError, "balanced"):
            self.p.start("P02", True)
        self.assertEqual(self.s, self.p.state())

    def test_missing_withdrawal_does_not_create_storage(self):
        path = self.db.parent / "missing" / "pilot.sqlite3"
        with self.assertRaises(FileNotFoundError):
            withdraw("P01", path)
        self.assertFalse(path.parent.exists())

    def test_wrong_database_is_never_initialized_by_admin_operations(self):
        import sqlite3

        path = self.db.with_name("other #1.db")
        path.touch()
        for operation in (lambda: records(path), lambda: withdraw("P01", path)):
            with self.assertRaises(sqlite3.OperationalError):
                operation()
            self.assertEqual(path.stat().st_size, 0)
