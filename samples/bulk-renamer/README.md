# Bulk Renamer

A small Windows desktop tool for renaming many files at once.

- Find and replace (plain text or regex), prefix, suffix, case, spaces to `_` or `-`, numbering (001, 002 ...).
- **Live preview** of every new name before anything changes.
- Flags problems first: duplicate names, names that already exist, characters Windows doesn't allow.
- **Undo last rename** button.

```
python bulk_renamer.py
```

Uses only Python's built-in tkinter. The rename rules live in `renamer_core.py`, separate from the window, so they can be tested on their own.
