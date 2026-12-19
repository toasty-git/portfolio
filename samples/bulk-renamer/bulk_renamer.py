"""Bulk Renamer: a small Windows desktop tool to rename many files at once,
with a live preview before anything changes and one-click undo.

Run:  python bulk_renamer.py      (needs only Python's built-in tkinter)
"""
from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from renamer_core import Rules, preview, rename_all, undo


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Bulk Renamer")
        self.geometry("900x560")
        self.folder: Path | None = None
        self.last_done: list[tuple[str, str]] = []

        top = ttk.Frame(self, padding=10)
        top.pack(fill="x")
        ttk.Button(top, text="Choose folder", command=self.choose).pack(side="left")
        self.folder_label = ttk.Label(top, text="No folder chosen")
        self.folder_label.pack(side="left", padx=10)

        opts = ttk.LabelFrame(self, text="Rules", padding=10)
        opts.pack(fill="x", padx=10)
        self.v = {k: tk.StringVar() for k in ("find", "replace", "prefix", "suffix", "start")}
        self.regex = tk.BooleanVar()
        self.spaces = tk.StringVar(value="keep")
        self.case = tk.StringVar(value="keep")
        fields = [("Find", "find"), ("Replace with", "replace"), ("Prefix", "prefix"),
                  ("Suffix", "suffix"), ("Number from", "start")]
        for col, (label, key) in enumerate(fields):
            ttk.Label(opts, text=label).grid(row=0, column=col, sticky="w")
            e = ttk.Entry(opts, textvariable=self.v[key], width=16)
            e.grid(row=1, column=col, padx=(0, 8))
            self.v[key].trace_add("write", lambda *_: self.refresh())
        ttk.Checkbutton(opts, text="Regex", variable=self.regex, command=self.refresh).grid(row=2, column=0, sticky="w", pady=6)
        ttk.Label(opts, text="Case").grid(row=2, column=1, sticky="e")
        ttk.Combobox(opts, textvariable=self.case, values=["keep", "lower", "upper", "title"], width=8, state="readonly").grid(row=2, column=2, sticky="w")
        ttk.Label(opts, text="Spaces").grid(row=2, column=3, sticky="e")
        ttk.Combobox(opts, textvariable=self.spaces, values=["keep", "_", "-", "none"], width=8, state="readonly").grid(row=2, column=4, sticky="w")
        self.case.trace_add("write", lambda *_: self.refresh())
        self.spaces.trace_add("write", lambda *_: self.refresh())

        self.tree = ttk.Treeview(self, columns=("old", "new", "note"), show="headings")
        for c, w in (("old", 340), ("new", 340), ("note", 160)):
            self.tree.heading(c, text={"old": "Current name", "new": "New name", "note": "Check"}[c])
            self.tree.column(c, width=w)
        self.tree.pack(fill="both", expand=True, padx=10, pady=10)

        bottom = ttk.Frame(self, padding=(10, 0, 10, 10))
        bottom.pack(fill="x")
        self.status = ttk.Label(bottom, text="")
        self.status.pack(side="left")
        ttk.Button(bottom, text="Undo last rename", command=self.undo).pack(side="right")
        ttk.Button(bottom, text="Rename files", command=self.go).pack(side="right", padx=8)

    def rules(self) -> Rules:
        start = self.v["start"].get().strip()
        sp = self.spaces.get()
        return Rules(find=self.v["find"].get(), replace=self.v["replace"].get(), use_regex=self.regex.get(),
                     prefix=self.v["prefix"].get(), suffix=self.v["suffix"].get(), case=self.case.get(),
                     spaces_to=None if sp == "keep" else ("" if sp == "none" else sp),
                     number_start=int(start) if start.isdigit() else None)

    def files(self) -> list[Path]:
        return [p for p in self.folder.iterdir() if p.is_file()] if self.folder else []

    def choose(self) -> None:
        d = filedialog.askdirectory()
        if d:
            self.folder = Path(d)
            self.folder_label.config(text=str(self.folder))
            self.refresh()

    def refresh(self) -> None:
        self.tree.delete(*self.tree.get_children())
        try:
            rows = preview(self.files(), self.rules())
        except Exception as e:  # e.g. a half-typed regex
            self.status.config(text=f"Rule error: {e}")
            return
        changed = 0
        for f, n, p in rows:
            changed += n != f.name and not p
            self.tree.insert("", "end", values=(f.name, n, p or ("ok" if n != f.name else "")))
        self.status.config(text=f"{changed} of {len(rows)} files will be renamed")
        self.rows = rows

    def go(self) -> None:
        if not self.folder:
            return
        if any(p for _, _, p in self.rows):
            if not messagebox.askyesno("Some files skipped", "Files marked with a problem will be skipped. Continue?"):
                return
        self.last_done = rename_all(self.rows)
        self.refresh()
        self.status.config(text=f"Renamed {len(self.last_done)} files. Undo is available.")

    def undo(self) -> None:
        if self.folder and self.last_done:
            undo(self.folder, self.last_done)
            self.last_done = []
            self.refresh()
            self.status.config(text="Undone.")


if __name__ == "__main__":
    App().mainloop()
