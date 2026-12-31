"""Read only designated Nuer fields from local UTF-8 exports."""

import csv
import json
from pathlib import Path


def unique_fields(pairs):
    # Field selection ignores surrounding whitespace and case. Check before
    # constructing a dict so even exact duplicates remain visible.
    if len({name.strip().casefold() for name, _ in pairs}) != len(pairs):
        raise ValueError("Duplicate JSON fields in corpus source")
    return dict(pairs)


def nuer_fields(obj, column):
    if isinstance(obj, list):
        for child in obj:
            yield from nuer_fields(child, column)
    elif isinstance(obj, dict):
        names = {str(k).strip().casefold(): k for k in obj}
        candidates = [column.casefold()] if column else ["nuer", "nus", "thok naath"]
        matches = [names[k] for k in candidates if k in names]
        if len(matches) > 1:
            raise ValueError("Multiple Nuer fields. Specify --column")
        if matches:
            value = obj[matches[0]]
            if value is not None and not isinstance(value, str):
                raise ValueError("Expected a text field")
            yield value or ""
        else:
            for child in obj.values():
                yield from nuer_fields(child, column)


def read_source(path, column=None):
    path = Path(path)
    suffix = path.suffix.lower()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        if suffix == ".txt":
            yield from stream
            return
        if suffix == ".csv":
            records = csv.DictReader(stream, strict=True)
            fields = records.fieldnames or []
            if len({s.strip().casefold() for s in fields}) != len(fields):
                raise ValueError("Duplicate CSV columns")
        elif suffix == ".jsonl":
            records = (
                json.loads(line, object_pairs_hook=unique_fields)
                for line in stream if line.strip()
            )
        elif suffix == ".json":
            records = [json.load(stream, object_pairs_hook=unique_fields)]
        else:
            raise ValueError("Expected CSV, JSON, JSONL or Nuer-only TXT")
        for i, record in enumerate(records, 1):
            if suffix == ".csv" and (None in record or None in record.values()):
                raise ValueError(f"Malformed CSV record {i}")
            found = False
            for text in nuer_fields(record, column):
                found = True
                yield text
            if not found:
                raise ValueError(f"No Nuer field in record {i}. Check --column")
