#!/usr/bin/env python3
"""PaperTrail — smart Downloads organizer with dry-run preview."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

# Category folders and how we detect them (first match wins).
RULES: list[tuple[str, list[str]]] = [
    ("Receipts", [r"receipt", r"invoice", r"order[-_]?confirm"]),
    ("Tax", [r"tax", r"irs", r"turbotax", r"return", r"w-?2", r"1099"]),
    ("Legal", [r"loan", r"agreement", r"contract", r"signed", r"notice", r"mortgage"]),
    ("Images", [r"\.(jpe?g|png|gif|webp|heic|bmp|tiff?)$"]),
    ("Installers", [r"\.(exe|msi|dmg|pkg)$", r"setup", r"installer", r"download"]),
    ("Documents", [r"\.pdf$", r"\.docx?$", r"\.xlsx?$", r"\.pptx?$", r"\.csv$"]),
]

DEFAULT_SOURCE = Path.home() / "Downloads"
DEFAULT_DEST = Path.home() / "Downloads" / "_PaperTrail"
LOG_FILE = "papertrail-log.jsonl"


@dataclass(frozen=True)
class Plan:
    source: Path
    name: str
    category: str
    destination: Path


def load_config(path: Path | None) -> dict:
    if path is None or not path.exists():
        return {}
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def classify(filename: str) -> str:
    lowered = filename.lower()
    for category, patterns in RULES:
        for pattern in patterns:
            if re.search(pattern, lowered):
                return category
    return "Other"


def iter_files(source: Path, include_hidden: bool = False) -> Iterable[Path]:
    if not source.exists():
        raise FileNotFoundError(f"Source folder not found: {source}")

    for entry in sorted(source.iterdir()):
        if not entry.is_file():
            continue
        if not include_hidden and entry.name.startswith("."):
            continue
        if entry.name == LOG_FILE:
            continue
        yield entry


def build_plan(source: Path, dest_root: Path) -> list[Plan]:
    plans: list[Plan] = []
    for file_path in iter_files(source):
        category = classify(file_path.name)
        target_dir = dest_root / category
        target_path = unique_path(target_dir / file_path.name)
        plans.append(
            Plan(
                source=file_path,
                name=file_path.name,
                category=category,
                destination=target_path,
            )
        )
    return plans


def unique_path(path: Path) -> Path:
    if not path.exists():
        return path
    stem, suffix = path.stem, path.suffix
    counter = 1
    while True:
        candidate = path.with_name(f"{stem} ({counter}){suffix}")
        if not candidate.exists():
            return candidate
        counter += 1


def summarize(plans: list[Plan]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for plan in plans:
        counts[plan.category] = counts.get(plan.category, 0) + 1
    return counts


def print_preview(plans: list[Plan], source: Path, dest_root: Path) -> None:
    counts = summarize(plans)
    total = len(plans)

    print()
    print("  PaperTrail — scan preview")
    print("  " + "=" * 40)
    print(f"  Source:  {source}")
    print(f"  Target:  {dest_root}")
    print(f"  Files:   {total}")
    print()

    if total == 0:
        print("  Nothing to organize. Downloads is already tidy!")
        print()
        return

    width = max(len(category) for category in counts)
    for category in sorted(counts, key=lambda key: (-counts[key], key)):
        bar = "#" * min(counts[category], 30)
        print(f"  {category:<{width}}  {counts[category]:>3}  {bar}")

    print()
    print("  Sample moves:")
    for plan in plans[:8]:
        print(f"    {plan.name}")
        print(f"      -> {plan.category}/{plan.destination.name}")
    if total > 8:
        print(f"    ... and {total - 8} more")
    print()


def append_log(log_path: Path, plan: Plan) -> None:
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "from": str(plan.source),
        "to": str(plan.destination),
        "category": plan.category,
    }
    with log_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record) + "\n")


def execute(plans: list[Plan], dest_root: Path, dry_run: bool) -> int:
    if not plans:
        return 0

    log_path = dest_root / LOG_FILE
    moved = 0

    for plan in plans:
        if dry_run:
            continue
        plan.destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(plan.source), str(plan.destination))
        append_log(log_path, plan)
        moved += 1

    return moved


def undo_last(dest_root: Path, count: int) -> int:
    log_path = dest_root / LOG_FILE
    if not log_path.exists():
        print("No moves logged yet. Nothing to undo.")
        return 0

    lines = log_path.read_text(encoding="utf-8").splitlines()
    if not lines:
        print("Move log is empty. Nothing to undo.")
        return 0

    restored = 0
    remaining = lines[:]

    for line in reversed(lines[-count:]):
        record = json.loads(line)
        current = Path(record["to"])
        original = Path(record["from"])

        if not current.exists():
            print(f"Skip (missing): {current}")
            remaining.pop()
            continue

        original.parent.mkdir(parents=True, exist_ok=True)
        target = unique_path(original) if original.exists() else original
        shutil.move(str(current), str(target))
        print(f"Restored: {current.name} -> {target}")
        remaining.pop()
        restored += 1

    log_path.write_text("\n".join(remaining) + ("\n" if remaining else ""), encoding="utf-8")
    return restored


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Organize Downloads into labeled folders with a safe dry-run preview.",
    )
    parser.add_argument(
        "--source",
        type=Path,
        default=None,
        help=f"Folder to scan (default: {DEFAULT_SOURCE})",
    )
    parser.add_argument(
        "--dest",
        type=Path,
        default=None,
        help=f"Organized output root (default: {DEFAULT_DEST})",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("config.json"),
        help="Optional config.json path",
    )

    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("scan", help="Preview how files would be sorted")

    tidy = sub.add_parser("tidy", help="Move files into category folders")
    tidy.add_argument(
        "--apply",
        action="store_true",
        help="Actually move files (default is dry-run)",
    )

    undo = sub.add_parser("undo", help="Restore the most recent moved files")
    undo.add_argument(
        "--count",
        type=int,
        default=10,
        help="How many recent moves to restore (default: 10)",
    )

    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    args = parse_args(argv or sys.argv[1:])
    config = load_config(args.config if args.config.exists() else None)

    source = args.source or Path(config.get("source", DEFAULT_SOURCE))
    dest_root = args.dest or Path(config.get("dest", DEFAULT_DEST))

    try:
        plans = build_plan(source, dest_root)
    except FileNotFoundError as error:
        print(error, file=sys.stderr)
        return 1

    if args.command == "scan":
        print_preview(plans, source, dest_root)
        print("  Run `py papertrail.py tidy` to preview moves again,")
        print("  or `py papertrail.py tidy --apply` to organize for real.")
        print()
        return 0

    if args.command == "tidy":
        dry_run = not args.apply
        print_preview(plans, source, dest_root)
        if dry_run:
            print("  Dry run only — no files were moved.")
            print("  Add --apply when you are happy with the plan.")
            print()
            return 0

        moved = execute(plans, dest_root, dry_run=False)
        print(f"  Moved {moved} file(s) into {dest_root}")
        print(f"  Logged to {dest_root / LOG_FILE}")
        print("  Undo with: py papertrail.py undo")
        print()
        return 0

    if args.command == "undo":
        restored = undo_last(dest_root, max(1, args.count))
        print(f"Restored {restored} file(s).")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
