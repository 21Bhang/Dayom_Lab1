"""Private operator commands. Stop the browser server before withdrawal."""

import argparse
import json
from pathlib import Path
from pilot_plan import CODES
from pilot_report import report
from pilot_store import records, withdraw


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="action", required=True)
    commands.add_parser("report")
    commands.add_parser("export").add_argument("file", type=Path)
    remove = commands.add_parser("withdraw")
    remove.add_argument("code", choices=CODES)
    remove.add_argument("--confirm", required=True, choices=["DELETE"])
    args = cli.parse_args()
    if args.action == "withdraw":
        print("Records removed", withdraw(args.code))
    elif args.action == "report":
        print(json.dumps(report(records()), indent=2))
    else:
        with args.file.open("x", encoding="utf8") as stream:
            for row in records():
                stream.write(json.dumps(row, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
