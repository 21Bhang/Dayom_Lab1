"""Build a private report directory linked to a completed training run."""

import argparse
import json
from pathlib import Path

from benchmarks.audit_v2 import audit
from benchmarks.compare_v2 import compare
from benchmarks.v2_summary import export


def write_report(destination, v1, folder, expansion, paths):
    inventory = audit(expansion, paths)
    summary = export(folder, expansion, inventory)
    destination.mkdir(parents=True, exist_ok=False)

    def save(name, obj):
        path = destination / name
        with path.open("x", encoding="utf-8") as f:
            json.dump(obj, f, indent=2, allow_nan=False)
            f.write("\n")
        return path

    save("corpus.json", inventory)
    report = save("training.json", summary)
    result = compare(v1, folder / "best.pt", expansion, report)
    for field in ("rows", "targets", "text_targets"):
        if result["v1"][field] != result["v2"][field]:
            raise ValueError("Inconsistent validation population")
    save("comparison.json", result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("destination", "v1", "folder", "expansion"):
        parser.add_argument(name, type=Path)
    parser.add_argument("paths", type=Path, nargs="+")
    write_report(**vars(parser.parse_args()))
