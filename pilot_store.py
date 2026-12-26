"""Use a separate local database for pilot records."""

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path

DB = Path(__file__).parent / "runs/pilot/pilot.sqlite3"


@contextmanager
def connect(db):
    db.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    conn = sqlite3.connect(db)
    try:
        with conn:
            conn.execute("""CREATE TABLE IF NOT EXISTS pilot(
              code TEXT, task TEXT, body TEXT, PRIMARY KEY(code,task))""")
            yield conn
    finally:
        conn.close()


def records(db=DB):
    if not db.exists():
        return []
    with connect(db) as conn:
        return [
            json.loads(row[0])
            for row in conn.execute("SELECT body FROM pilot ORDER BY rowid")
        ]


def save(row, db=DB):
    with connect(db) as conn:
        try:
            conn.execute(
                "INSERT INTO pilot VALUES(?,?,?)",
                (row["code"], row["task"], json.dumps(row)),
            )
        except sqlite3.IntegrityError as exc:
            raise ValueError("Task already recorded. Resume with your code.") from exc


def withdraw(code, db=DB):
    with connect(db) as conn:
        return conn.execute("DELETE FROM pilot WHERE code=?", (code,)).rowcount
