"""Store only explicit submissions. Export locally without a web endpoint."""

from contextlib import closing
import json
from pathlib import Path
import sqlite3
from sys import argv

from studio_chat import ROOT, VERSIONS

DB = ROOT / "runs" / "studio" / "reviews.sqlite3"
FIELDS = ("meaning", "grammar", "spelling", "naturalness")


def validated_scores(data, count):
    ratings = data.get("ratings")
    if not isinstance(ratings, list) or len(ratings) != count:
        raise ValueError("Rate every answer.")
    for row in ratings:
        if (
            not isinstance(row, dict)
            or set(row) != set(FIELDS)
            or any(type(n) is not int or not 1 <= n <= 5 for n in row.values())
        ):
            raise ValueError("Choose a score from 1 to 5 for each question.")
    choice = data.get("choice")
    if count == 2 and choice not in ("A", "B", "tie", "neither"):
        raise ValueError("Choose a preference.")
    return ratings, choice


def validated(chats, data):
    uid = data.get("id")
    item = chats.get(uid)
    if data.get("consent") is not True:
        raise ValueError("Consent is required.")
    ratings, choice = validated_scores(data, len(item["order"]))
    record = dict(
        id=uid,
        **item,
        ratings=ratings,
        consent=True,
        checkpoints=VERSIONS,
        choice=choice if item["mode"] == "blind" else None,
    )
    for field in ("correction", "notes", "dialect"):
        value = data.get(field, "")
        if not isinstance(value, str) or len(value) > 1000:
            raise ValueError("Shorten your feedback.")
        record[field] = value.strip()
    return record


def submit(chats, data, db=DB):
    record = validated(chats, data)
    uid = record["id"]
    db.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS reviews(id TEXT PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP, body TEXT)"
        )
        try:
            conn.execute(
                "INSERT INTO reviews(id, body) VALUES (?,?)", (uid, json.dumps(record))
            )
        except sqlite3.IntegrityError as exc:
            raise ValueError("Already saved for this turn.") from exc
    return {"saved": True}


def write_export(path, rows):
    """Remove incomplete exports without touching an existing destination."""
    stream = path.open("x", encoding="utf8")
    try:
        with stream:
            for row in rows:
                stream.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")
    except BaseException:
        path.unlink(missing_ok=True)
        raise


def export(path, db=DB):
    if not db.exists():
        raise ValueError("No reviews saved yet.")
    with closing(sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True)) as conn:
        rows = conn.execute("SELECT created,body FROM reviews ORDER BY rowid")
        write_export(path, (
            dict(created_utc=created, **json.loads(body)) for created, body in rows
        ))


if __name__ == "__main__":
    export(Path(argv[1]))
