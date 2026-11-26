"""Record a verified first-clear reward and export a portable CSV ledger."""

import argparse
import csv
from io import StringIO
import json
from pathlib import Path

from PIL import Image

from control_lock import ROOT, acquire, publish

LEDGER = ROOT / "cache" / "ledger.json"
DIFFICULTY = {"normal": "普通", "raid": "突袭"}


def read_ledger():
    if LEDGER.is_file():
        return json.loads(LEDGER.read_text(encoding="utf-8"))
    return {}


def record(battle, note):
    run = json.loads((battle / "run.json").read_text(encoding="utf-8"))
    if run["practice"]:
        raise SystemExit("演习无法登记奖励")
    evidence = battle / "reward.png"
    if not evidence.is_file():
        raise SystemExit("请先核对关号、难度、三星或突袭通关及首掉源石，再保存为 reward.png")
    with Image.open(evidence, formats=["PNG"]) as picture:
        picture.verify()

    key = f'{run["stage"]} {DIFFICULTY[run["difficulty"]]}'
    ledger = read_ledger()
    if key in ledger:
        print(f"{key} 首掉已登记")
        return
    ledger[key] = {
        "stage": run["stage"],
        "difficulty": run["difficulty"],
        "reward": 1,
        "note": note,
        "source": str(evidence.relative_to(ROOT)),
    }
    publish(LEDGER, (json.dumps(ledger, ensure_ascii=False, indent=2) + "\n").encode())
    print(f"{key} 首掉 +1")


def export_csv():
    out = StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=["stage", "difficulty", "reward", "note", "source"])
    writer.writeheader()
    writer.writerows(read_ledger().values())
    path = ROOT / "cache" / "first-clears.csv"
    publish(path, out.getvalue().encode("utf-8-sig"))
    print(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    log = commands.add_parser("record")
    log.add_argument("battle", type=Path)
    log.add_argument("--note", required=True)
    commands.add_parser("csv")
    args = parser.parse_args()
    with acquire():
        if args.command == "record":
            battle = args.battle.resolve()
            if battle.parent != ROOT / "cache" / "battles":
                parser.error("battle must be a run directory under cache/battles")
            record(battle, args.note)
        else:
            export_csv()


if __name__ == "__main__":
    main()
