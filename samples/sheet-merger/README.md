# Sheet Merger

Combines a folder of CSV and Excel files (every sheet) into one clean Excel report.

- Lines up columns even when headers differ (`Order Date`, `order date`, `ORDER DATE`).
- Trims text, drops empty rows and exact duplicates.
- Turns `$1,250.00` into a real number and mixed date formats into real dates.
- Writes an **All data** sheet (filters, frozen header, sized columns) and a **Summary** sheet with totals per group.

```
pip install -r requirements.txt
python sheet_merger.py "C:\Reports\December" -o report.xlsx --group-by Region --sum Amount
```
