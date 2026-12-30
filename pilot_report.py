"""Decode paired choices without exporting free text."""

from collections import Counter
from statistics import mean
from pilot_plan import CODES, TASKS, VERSION
from studio_feedback import FIELDS


def summary(rows):
    rated = [r for r in rows if r["status"] == "rate"]
    choices = Counter(dict.fromkeys(("v4", "v5", "tie", "neither"), 0))
    for row in rated:
        choice = row["choice"]
        choices[
            row["order"]["AB".index(choice)] if choice in ("A", "B") else choice
        ] += 1
    scores = {}
    for model in ("v4", "v5"):
        scores[model] = {}
        for field in FIELDS:
            by_reader = []
            for code in CODES:
                values = [
                    r["ratings"][r["order"].index(model)][field]
                    for r in rated
                    if r["code"] == code
                ]
                if values:
                    by_reader.append(mean(values))
            scores[model][field] = round(mean(by_reader), 3) if by_reader else None
    return dict(
        attempted=len(rows),
        rated=len(rated),
        skipped=len(rows) - len(rated),
        speakers=len({r["code"] for r in rated}),
        preferences=choices,
        a_side=Counter(r["order"][0] for r in rated),
        reader_means=scores,
    )


def report(rows):
    if any(r["version"] != VERSION for r in rows):
        raise ValueError("Mixed pilot versions")
    counts = Counter(r["code"] for r in rows)
    tasks = {
        t["id"]: summary([r for r in rows if r["task"] == t["id"]]) for t in TASKS
    }
    return dict(
        version=VERSION,
        planned=len(CODES) * len(TASKS),
        completed_visits=sum(n == len(TASKS) for n in counts.values()),
        overall=summary(rows),
        tasks=tasks,
        under_reviewed_tasks=[key for key, result in tasks.items() if result["rated"] < 3],
    )
