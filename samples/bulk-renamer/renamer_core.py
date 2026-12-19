"""Rename rules for Bulk Renamer. Kept separate from the window so it can be tested alone."""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Rules:
    find: str = ""
    replace: str = ""
    use_regex: bool = False
    prefix: str = ""
    suffix: str = ""
    case: str = "keep"          # keep | lower | upper | title
    spaces_to: str | None = None  # e.g. "_" or "-"
    number_start: int | None = None  # add 001, 002 ... when set
    number_digits: int = 3


def new_name(path: Path, rules: Rules, index: int) -> str:
    stem, ext = path.stem, path.suffix
    if rules.find:
        if rules.use_regex:
            stem = re.sub(rules.find, rules.replace, stem)
        else:
            stem = stem.replace(rules.find, rules.replace)
    if rules.case == "lower":
        stem = stem.lower()
    elif rules.case == "upper":
        stem = stem.upper()
    elif rules.case == "title":
        stem = stem.title()
    if rules.spaces_to is not None:
        stem = re.sub(r"\s+", rules.spaces_to, stem.strip())
    if rules.number_start is not None:
        stem = f"{stem}_{rules.number_start + index:0{rules.number_digits}d}"
    return f"{rules.prefix}{stem}{rules.suffix}{ext}"


INVALID = set('<>:"/\\|?*')


def preview(files: list[Path], rules: Rules) -> list[tuple[Path, str, str]]:
    """Return (file, new name, problem) for each file. problem is '' when OK."""
    rows, seen = [], set()
    for i, f in enumerate(sorted(files)):
        name = new_name(f, rules, i)
        problem = ""
        if not name or name.startswith("."):
            problem = "empty name"
        elif INVALID & set(name):
            problem = "invalid character"
        elif name.lower() in seen:
            problem = "duplicate name"
        elif name != f.name and (f.parent / name).exists():
            problem = "file already exists"
        seen.add(name.lower())
        rows.append((f, name, problem))
    return rows


def rename_all(rows: list[tuple[Path, str, str]]) -> list[tuple[str, str]]:
    """Rename only rows with no problem. Two passes so a->b, b->a swaps work."""
    ok = [(f, n) for f, n, p in rows if not p and n != f.name]
    temps = []
    for i, (f, n) in enumerate(ok):
        tmp = f.with_name(f".renaming_{i}{f.suffix}")
        f.rename(tmp)
        temps.append((tmp, f.parent / n, f.name))
    done = []
    for tmp, final, old in temps:
        tmp.rename(final)
        done.append((old, final.name))
    return done


def undo(folder: Path, done: list[tuple[str, str]]) -> None:
    for old, new in reversed(done):
        p = folder / new
        if p.exists():
            p.rename(folder / old)
