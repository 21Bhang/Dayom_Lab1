"""Single-station pilot. Never expose the mapping to browser clients."""

import secrets
from pilot_plan import plan, VERSION
from pilot_store import DB, records, save
from studio_chat import Chats
from studio_feedback import validated


class Pilot:
    def __init__(self, respond, db=DB):
        self.chats = Chats(respond)
        self.db = db
        self.stop()

    def stop(self):
        self.chats.items.clear()
        self.token = self.code = self.parent = None
        self.pending = []
        self.orders = []

    def start(self, code, consent):
        if consent is not True:
            raise ValueError("Voluntary consent required.")
        tasks = plan(code)
        previous = [r for r in records(self.db) if r["code"] == code]
        if any(r["version"] != VERSION for r in previous):
            raise ValueError("Archive the previous pilot before changing versions.")
        self.stop()
        self.code, self.token = code, secrets.token_hex(16)
        done = {r["task"] for r in previous}
        self.pending = [t for t in tasks if t["id"] not in done]
        for side in ("v4", "v5"):
            count = sum(r["order"][0] == side for r in previous)
            self.orders += [side] * (len(tasks) // 2 - count)
        secrets.SystemRandom().shuffle(self.orders)
        return self.state()

    def state(self):
        if not self.pending:
            self.stop()
            return {"finished": True}
        return dict(task=self.pending[0], remaining=len(self.pending), token=self.token)

    def handle(self, data):
        action = data.get("action")
        if action == "start":
            return self.start(data.get("code"), data.get("consent"))
        if not self.token or data.get("token") != self.token:
            raise ValueError("Session ended. Resume with your assigned code.")
        if action == "stop":
            self.stop()
            return {}
        task = self.pending[0]
        if data.get("task") != task["id"]:
            raise ValueError("Stale task.")
        order = ["v4", "v5"] if self.orders[0] == "v4" else ["v5", "v4"]
        needed = 2 if task["follow"] else 1
        count = len(self.chats.items)
        if action == "send" and count < needed:
            result = self.chats.send(
                "blind", data.get("text"), self.parent, blind_order=order
            )
            self.parent = result["id"]
            return result
        if action == "rate" and count == needed and self.parent == data.get("id"):
            row = validated(self.chats, data)
        elif action == "skip":
            row = dict(order=order)
        else:
            raise ValueError("Complete all turns before rating or skip this task.")
        row.update(version=VERSION, code=self.code, task=task["id"], status=action)
        save(row, self.db)
        self.parent = None
        self.chats.items.clear()
        self.pending.pop(0)
        self.orders.pop(0)
        return self.state()
