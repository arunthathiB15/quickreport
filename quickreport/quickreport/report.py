"""
quickreport/report.py
Public API — the Report class.
"""

import os
from quickreport.analyzer import analyze
from quickreport.renderer import render_html


class Report:
    """
    Generate a beautiful HTML report from a CSV file.

    Usage:
        from quickreport import Report

        r = Report("sales.csv")
        r.generate("report.html")

        # Or get the HTML string directly
        html = r.to_html()
    """

    def __init__(self, filepath: str):
        """
        Load and analyze a CSV file.

        Args:
            filepath: Path to the CSV file.

        Raises:
            FileNotFoundError: If the file doesn't exist.
            ValueError: If the file has no headers.
        """
        self.filepath = filepath
        self._data = analyze(filepath)

    @property
    def rows(self) -> int:
        """Number of rows in the CSV."""
        return self._data["rows"]

    @property
    def columns(self) -> int:
        """Number of columns in the CSV."""
        return self._data["columns"]

    @property
    def headers(self):
        """List of column names."""
        return self._data["headers"]

    @property
    def summary(self) -> dict:
        """Quick summary dict of the dataset."""
        stats = self._data["column_stats"]
        return {
            "filename": self._data["filename"],
            "rows": self.rows,
            "columns": self.columns,
            "numeric_columns": [c for c in self.headers if stats[c]["type"] == "numeric"],
            "text_columns":    [c for c in self.headers if stats[c]["type"] == "text"],
            "columns_with_nulls": [c for c in self.headers if stats[c]["nulls"] > 0],
            "total_nulls": sum(stats[c]["nulls"] for c in self.headers),
        }

    def to_html(self) -> str:
        """Return the full HTML report as a string."""
        return render_html(self._data)

    def generate(self, output_path: str = None) -> str:
        """
        Write the HTML report to a file.

        Args:
            output_path: Where to save the report.
                         Defaults to <original_filename>_report.html

        Returns:
            The path where the report was saved.
        """
        if output_path is None:
            base = os.path.splitext(self._data["filename"])[0]
            output_path = f"{base}_report.html"

        html = self.to_html()
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(html)

        return output_path


def generate(csv_path: str, output_path: str = None) -> str:
    """
    Convenience function — generate a report in one line.

    Usage:
        from quickreport import generate
        generate("sales.csv", "report.html")
    """
    r = Report(csv_path)
    return r.generate(output_path)
