# Folder Sorter

Sorts a messy folder (like Downloads) into subfolders by file type: Images, Documents, Spreadsheets, Video and more.

- **Preview first:** shows what would move before anything changes.
- **Never overwrites:** a second `report.pdf` becomes `report (1).pdf`.
- **Undo:** every run writes a log, and `--undo` puts every file back.
- **No installs:** uses only Python's standard library.

```
python folder_sorter.py "C:\Users\me\Downloads"           # preview
python folder_sorter.py "C:\Users\me\Downloads" --apply   # sort
python folder_sorter.py "C:\Users\me\Downloads" --undo    # put back
```

Edit the `CATEGORIES` table at the top of the file to add your own folders.
