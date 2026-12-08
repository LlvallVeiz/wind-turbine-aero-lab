"""Small CSV/JSON writers shared by the CLI and the report builder."""

import csv
import json
from pathlib import Path


def write_csv(rows, path, fieldnames=None):
    """Write a list of dict rows to ``path``; returns the Path."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        raise ValueError("no rows to write")
    names = fieldnames or list(rows[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=names)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in names})
    return path


def write_json(obj, path):
    """Write ``obj`` as indented JSON to ``path``; returns the Path."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    return path


def fmt(value, digits: int = 3) -> str:
    """Format a float with fixed digits, trimming nothing (stable output)."""
    return f"{value:.{digits}f}"
