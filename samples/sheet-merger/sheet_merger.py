"""Sheet Merger: combine a folder of CSV and Excel files into one clean,
formatted Excel report with a summary sheet.

Usage:
    python sheet_merger.py "C:/Reports/2026-12" -o merged_report.xlsx
    python sheet_merger.py ./exports -o report.xlsx --group-by Region --sum Amount

What it does:
  1. Reads every .csv, .xlsx and .xls file in the folder (all sheets).
  2. Lines up columns even when headers differ in case or spacing.
  3. Cleans the data: trims text, drops empty rows and exact duplicates,
     turns date and number columns into real dates and numbers.
  4. Writes an Excel file with an "All data" sheet (filters, frozen header,
     sized columns) and a "Summary" sheet with totals per group.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import pandas as pd
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter


def clean_header(h: object) -> str:
    h = re.sub(r"\s+", " ", str(h)).strip()
    return h.title() if h else "Unnamed"


def read_folder(folder: Path) -> tuple[pd.DataFrame, list[str]]:
    frames, report = [], []
    for f in sorted(folder.iterdir()):
        ext = f.suffix.lower()
        if f.name.startswith("~$"):  # Excel lock files
            continue
        if ext == ".csv":
            sheets = {"": pd.read_csv(f, dtype=str, keep_default_na=False)}
        elif ext in (".xlsx", ".xls"):
            sheets = pd.read_excel(f, sheet_name=None, dtype=str, keep_default_na=False)
        else:
            continue
        for sheet, df in sheets.items():
            df = df.rename(columns=clean_header)
            df.insert(0, "Source", f.name + (f" / {sheet}" if len(sheets) > 1 else ""))
            frames.append(df)
            report.append(f"{f.name}{' / ' + sheet if len(sheets) > 1 else ''}: {len(df)} rows")
    if not frames:
        raise SystemExit("No CSV or Excel files found in that folder.")
    return pd.concat(frames, ignore_index=True), report


def clean(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    stats = {"rows_in": len(df)}
    df = df.apply(lambda s: s.str.strip() if pd.api.types.is_string_dtype(s) else s)
    df = df.replace("", pd.NA)
    data_cols = [c for c in df.columns if c != "Source"]
    df = df.dropna(how="all", subset=data_cols)
    stats["empty_removed"] = stats["rows_in"] - len(df)
    before = len(df)
    df = df.drop_duplicates(subset=data_cols)
    stats["duplicates_removed"] = before - len(df)

    for c in data_cols:
        s = df[c].dropna()
        if s.empty:
            continue
        nums = pd.to_numeric(s.str.replace(r"[$,€£\s]", "", regex=True), errors="coerce")
        if nums.notna().mean() >= 0.9:
            df[c] = pd.to_numeric(df[c].str.replace(r"[$,€£\s]", "", regex=True), errors="coerce")
            continue
        if re.search(r"date|day|time", c, re.I):
            df[c] = pd.to_datetime(df[c], errors="coerce", format="mixed")
    stats["rows_out"] = len(df)
    return df.reset_index(drop=True), stats


def write_report(df: pd.DataFrame, out: Path, group_by: str | None, sum_col: str | None) -> None:
    with pd.ExcelWriter(out, engine="openpyxl") as xw:
        df.to_excel(xw, sheet_name="All data", index=False)
        if group_by and group_by in df.columns:
            g = df.groupby(group_by, dropna=False)
            summary = g.size().rename("Rows").to_frame()
            if sum_col and sum_col in df.columns:
                summary[f"Total {sum_col}"] = g[sum_col].sum()
            summary = summary.sort_values(summary.columns[-1], ascending=False).reset_index()
            total = {group_by: "Total", **{c: summary[c].sum() for c in summary.columns[1:]}}
            summary = pd.concat([summary, pd.DataFrame([total])], ignore_index=True)
            summary.to_excel(xw, sheet_name="Summary", index=False)

        head = PatternFill("solid", fgColor="111111")
        for ws in xw.book.worksheets:
            for cell in ws[1]:
                cell.font = Font(bold=True, color="FFFFFF")
                cell.fill = head
            ws.freeze_panes = "A2"
            ws.auto_filter.ref = ws.dimensions
            for i, col in enumerate(ws.iter_cols(min_row=1, max_row=min(ws.max_row, 200)), 1):
                width = max(len(str(c.value)) if c.value is not None else 0 for c in col)
                ws.column_dimensions[get_column_letter(i)].width = min(max(width + 2, 10), 45)
                for c in col[1:]:
                    header = str(col[0].value).lower()
                    if isinstance(c.value, (int, float)) and ("amount" in header or "total" in header):
                        c.number_format = "#,##0.00"
                    elif hasattr(c.value, "year"):
                        c.number_format = "yyyy-mm-dd"
            if ws.title == "Summary":
                for cell in ws[ws.max_row]:
                    cell.font = Font(bold=True)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Merge CSV and Excel files into one clean report.")
    p.add_argument("folder", type=Path)
    p.add_argument("-o", "--output", type=Path, default=Path("merged_report.xlsx"))
    p.add_argument("--group-by", help="column to summarise by, e.g. Region")
    p.add_argument("--sum", dest="sum_col", help="number column to total, e.g. Amount")
    a = p.parse_args(argv)

    df, report = read_folder(a.folder)
    for line in report:
        print(f"  read {line}")
    df, s = clean(df)
    gb = clean_header(a.group_by) if a.group_by else None
    sc = clean_header(a.sum_col) if a.sum_col else None
    write_report(df, a.output, gb, sc)
    print(f"Rows in: {s['rows_in']}  empty removed: {s['empty_removed']}  "
          f"duplicates removed: {s['duplicates_removed']}  rows out: {s['rows_out']}")
    print(f"Saved {a.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
