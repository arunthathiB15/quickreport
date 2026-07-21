"""
quickreport/analyzer.py
Reads a CSV and computes all stats needed for the report.
"""

import csv
import os
from typing import Any, Dict, List, Optional


def _try_number(value: str):
    """Try to parse a string as int or float."""
    try:
        return int(value)
    except ValueError:
        pass
    try:
        return float(value)
    except ValueError:
        pass
    return None


def analyze(filepath: str) -> Dict:
    """
    Read a CSV file and return a full analysis dict.

    Returns:
        {
            "filename": str,
            "rows": int,
            "columns": int,
            "headers": [str, ...],
            "preview": [[...], ...],       # first 5 rows
            "column_stats": {
                "col_name": {
                    "type": "numeric" | "text",
                    "nulls": int,
                    "unique": int,
                    "min": ..., "max": ..., "mean": ...,  # numeric only
                    "top_values": [(value, count), ...],   # text only
                    "values": [...],                       # all values for charts
                }
            }
        }
    """
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"File not found: {filepath}")

    rows = []
    with open(filepath, "r", encoding="utf-8-sig", errors="ignore", newline="") as f:
        reader = csv.DictReader(f)
        headers = reader.fieldnames or []
        for row in reader:
            rows.append(row)

    if not headers:
        raise ValueError("CSV file has no headers.")

    total_rows = len(rows)
    preview = [list(r.values()) for r in rows[:5]]

    column_stats = {}
    for col in headers:
        raw_values = [r.get(col, "") for r in rows]
        nulls = sum(1 for v in raw_values if v.strip() == "")
        non_null = [v for v in raw_values if v.strip() != ""]

        # Try to detect numeric column
        numeric_vals = []
        is_numeric = False
        if non_null:
            parsed = [_try_number(v) for v in non_null]
            numeric_vals = [p for p in parsed if p is not None]
            # Column is numeric if >80% of non-null values parse as numbers
            is_numeric = len(numeric_vals) / len(non_null) > 0.8

        unique_count = len(set(non_null))

        if is_numeric and numeric_vals:
            column_stats[col] = {
                "type": "numeric",
                "nulls": nulls,
                "unique": unique_count,
                "min": min(numeric_vals),
                "max": max(numeric_vals),
                "mean": round(sum(numeric_vals) / len(numeric_vals), 2),
                "values": numeric_vals[:100],  # cap for chart rendering
            }
        else:
            # Count top values
            from collections import Counter
            counts = Counter(non_null)
            top_values = counts.most_common(8)
            column_stats[col] = {
                "type": "text",
                "nulls": nulls,
                "unique": unique_count,
                "top_values": top_values,
                "values": [v for v, _ in top_values],
            }

    return {
        "filename": os.path.basename(filepath),
        "filepath": filepath,
        "rows": total_rows,
        "columns": len(headers),
        "headers": list(headers),
        "preview": preview,
        "column_stats": column_stats,
    }
