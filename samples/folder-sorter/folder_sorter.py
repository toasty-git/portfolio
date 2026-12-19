"""Folder Sorter: tidy a messy folder by sorting files into subfolders by type.

Usage:
    python folder_sorter.py "C:/Users/me/Downloads"            # preview only
    python folder_sorter.py "C:/Users/me/Downloads" --apply    # move files
    python folder_sorter.py "C:/Users/me/Downloads" --undo     # put them back

Every real run writes a log (.folder_sorter_log.json) so it can be undone.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

# Map each category folder to the file extensions it should hold.
CATEGORIES: dict[str, set[str]] = {
    "Images": {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".heic", ".svg"},
    "Documents": {".pdf", ".doc", ".docx", ".txt", ".rtf", ".odt", ".md"},
    "Spreadsheets": {".xls", ".xlsx", ".csv", ".ods"},
    "Presentations": {".ppt", ".pptx", ".key", ".odp"},
    "Audio": {".mp3", ".wav", ".flac", ".m4a", ".aac", ".ogg"},
    "Video": {".mp4", ".mov", ".mkv", ".avi", ".webm"},
    "Archives": {".zip", ".rar", ".7z", ".tar", ".gz"},
    "Installers": {".exe", ".msi", ".dmg", ".pkg"},
    "Code": {".py", ".js", ".ts", ".html", ".css", ".json", ".lua", ".luau"},
}
OTHER = "Other"
LOG_NAME = ".folder_sorter_log.json"


def category_for(path: Path) -> str:
    ext = path.suffix.lower()
    for name, exts in CATEGORIES.items():
        if ext in exts:
            return name
    return OTHER


def unique_target(target: Path) -> Path:
    """Never overwrite: report.pdf -> report (1).pdf if the name is taken."""
    if not target.exists():
        return target
    n = 1
    while True:
        candidate = target.with_name(f"{target.stem} ({n}){target.suffix}")
        if not candidate.exists():
            return candidate
        n += 1


def plan(folder: Path) -> list[tuple[Path, Path]]:
    """Work out every move without touching anything."""
    moves = []
    for item in sorted(folder.iterdir()):
        if item.is_file() and item.name != LOG_NAME and not item.name.startswith("."):
            moves.append((item, folder / category_for(item) / item.name))
    return moves


def apply(folder: Path, moves: list[tuple[Path, Path]]) -> list[dict]:
    done = []
    for src, dst in moves:
        dst.parent.mkdir(exist_ok=True)
        final = unique_target(dst)
        shutil.move(str(src), str(final))
        done.append({"from": str(src), "to": str(final)})
    (folder / LOG_NAME).write_text(json.dumps(done, indent=2), encoding="utf-8")
    return done


def undo(folder: Path) -> int:
    log = folder / LOG_NAME
    if not log.exists():
        print("Nothing to undo: no log found in this folder.")
        return 0
    entries = json.loads(log.read_text(encoding="utf-8"))
    for e in reversed(entries):
        src, dst = Path(e["to"]), Path(e["from"])
        if src.exists():
            shutil.move(str(src), str(unique_target(dst)))
    # Remove category folders left empty.
    for name in [*CATEGORIES, OTHER]:
        d = folder / name
        if d.is_dir() and not any(d.iterdir()):
            d.rmdir()
    log.unlink()
    return len(entries)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Sort a folder's files into subfolders by type.")
    p.add_argument("folder", type=Path)
    g = p.add_mutually_exclusive_group()
    g.add_argument("--apply", action="store_true", help="actually move the files")
    g.add_argument("--undo", action="store_true", help="reverse the last run")
    a = p.parse_args(argv)

    folder = a.folder.expanduser().resolve()
    if not folder.is_dir():
        print(f"Not a folder: {folder}")
        return 1
    if a.undo:
        print(f"Restored {undo(folder)} files.")
        return 0

    moves = plan(folder)
    if not moves:
        print("Nothing to sort.")
        return 0
    counts: dict[str, int] = {}
    for _, dst in moves:
        counts[dst.parent.name] = counts.get(dst.parent.name, 0) + 1
    for name, n in sorted(counts.items(), key=lambda kv: -kv[1]):
        print(f"  {name:<14} {n:>4} file{'s' if n != 1 else ''}")
    if a.apply:
        apply(folder, moves)
        print(f"Moved {len(moves)} files. Run with --undo to put them back.")
    else:
        print(f"Preview: {len(moves)} files would move. Add --apply to do it.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
