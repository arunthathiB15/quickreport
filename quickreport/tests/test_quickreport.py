"""
tests/test_quickreport.py
Full test suite for quickreport.
Run with: pytest tests/ -v
"""

import os
import csv
import pytest
import tempfile
from quickreport.analyzer import analyze
from quickreport.report import Report, generate


# ── Helpers ───────────────────────────────────────────────────────────────────

def write_csv(rows, headers):
    """Write rows to a temp CSV file and return the path."""
    f = tempfile.NamedTemporaryFile(
        mode="w", suffix=".csv", delete=False, newline=""
    )
    writer = csv.DictWriter(f, fieldnames=headers)
    writer.writeheader()
    writer.writerows(rows)
    f.close()
    return f.name


SAMPLE_HEADERS = ["name", "age", "salary", "city"]
SAMPLE_ROWS = [
    {"name": "Alice",   "age": "30", "salary": "50000", "city": "Chennai"},
    {"name": "Bob",     "age": "25", "salary": "45000", "city": "Mumbai"},
    {"name": "Charlie", "age": "35", "salary": "60000", "city": "Chennai"},
    {"name": "Diana",   "age": "28", "salary": "55000", "city": "Delhi"},
    {"name": "Eve",     "age": "",   "salary": "48000", "city": "Mumbai"},
]


# ── Analyzer tests ────────────────────────────────────────────────────────────

class TestAnalyzer:

    def test_basic_row_count(self):
        path = write_csv(SAMPLE_ROWS, SAMPLE_HEADERS)
        data = analyze(path)
        assert data["rows"] == 5

    def test_column_count(self):
        path = write_csv(SAMPLE_ROWS, SAMPLE_HEADERS)
        data = analyze(path)
        assert data["columns"] == 4

    def test_headers_detected(self):
        path = write_csv(SAMPLE_ROWS, SAMPLE_HEADERS)
        data = analyze(path)
        assert data["headers"] == SAMPLE_HEADERS

    def test_numeric_column_detected(self):
        path = write_csv(SAMPLE_ROWS, SAMPLE_HEADERS)
        data = analyze(path)
        assert data["column_stats"]["age"]["type"] == "numeric"
        assert data["column_stats"]["salary"]["type"] == "numeric"

    def test_text_column_detected(self):
        path = write_csv(SAMPLE_ROWS, SAMPLE_HEADERS)
        data = analyze(path)
        assert data["column_stats"]["name"]["type"] == "text"
        assert data["column_stats"]["city"]["type"] == "text"

    def test_null_count(self):
        path = write_csv(SAMPLE_ROWS, SAMPLE_HEADERS)
        data = analyze(path)
        # Eve has empty age
        assert data["column_stats"]["age"]["nulls"] == 1
        assert data["column_stats"]["name"]["nulls"] == 0

    def test_numeric_stats(self):
        path = write_csv(SAMPLE_ROWS, SAMPLE_HEADERS)
        data = analyze(path)
        salary = data["column_stats"]["salary"]
        assert salary["min"] == 45000
        assert salary["max"] == 60000
        assert salary["mean"] == pytest.approx(51600, rel=0.01)

    def test_unique_count(self):
        path = write_csv(SAMPLE_ROWS, SAMPLE_HEADERS)
        data = analyze(path)
        # city has 3 unique values: Chennai, Mumbai, Delhi
        assert data["column_stats"]["city"]["unique"] == 3

    def test_top_values_text_column(self):
        path = write_csv(SAMPLE_ROWS, SAMPLE_HEADERS)
        data = analyze(path)
        top = dict(data["column_stats"]["city"]["top_values"])
        assert top.get("Chennai") == 2
        assert top.get("Mumbai") == 2

    def test_preview_rows(self):
        path = write_csv(SAMPLE_ROWS, SAMPLE_HEADERS)
        data = analyze(path)
        assert len(data["preview"]) <= 5
        first_row = data["preview"][0]
        if isinstance(first_row, dict):
            assert first_row.get("name") == "Alice"
        else:
            assert "Alice" in str(first_row)

    def test_file_not_found(self):
        with pytest.raises(FileNotFoundError):
            analyze("/nonexistent/file.csv")

    def test_empty_csv(self):
        f = tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False
        )
        f.write("name,age\n")
        f.close()
        data = analyze(f.name)
        assert data["rows"] == 0

    def test_single_column(self):
        path = write_csv(
            [{"score": "90"}, {"score": "85"}, {"score": "78"}],
            ["score"]
        )
        data = analyze(path)
        assert data["columns"] == 1
        assert data["column_stats"]["score"]["type"] == "numeric"


# ── Report tests ──────────────────────────────────────────────────────────────

class TestReport:

    def test_report_loads(self):
        path = write_csv(SAMPLE_ROWS, SAMPLE_HEADERS)
        r = Report(path)
        assert r is not None

    def test_report_rows_property(self):
        path = write_csv(SAMPLE_ROWS, SAMPLE_HEADERS)
        r = Report(path)
        assert r.rows == 5

    def test_report_columns_property(self):
        path = write_csv(SAMPLE_ROWS, SAMPLE_HEADERS)
        r = Report(path)
        assert r.columns == 4

    def test_report_headers_property(self):
        path = write_csv(SAMPLE_ROWS, SAMPLE_HEADERS)
        r = Report(path)
        assert r.headers == SAMPLE_HEADERS

    def test_to_html_returns_string(self):
        path = write_csv(SAMPLE_ROWS, SAMPLE_HEADERS)
        r = Report(path)
        html = r.to_html()
        assert isinstance(html, str)
        assert len(html) > 100

    def test_to_html_contains_column_names(self):
        path = write_csv(SAMPLE_ROWS, SAMPLE_HEADERS)
        r = Report(path)
        html = r.to_html()
        for col in SAMPLE_HEADERS:
            assert col in html

    def test_to_html_is_valid_html(self):
        path = write_csv(SAMPLE_ROWS, SAMPLE_HEADERS)
        r = Report(path)
        html = r.to_html()
        assert "<html" in html
        assert "</html>" in html
        assert "<body" in html

    def test_generate_creates_file(self):
        path = write_csv(SAMPLE_ROWS, SAMPLE_HEADERS)
        with tempfile.TemporaryDirectory() as tmpdir:
            out = os.path.join(tmpdir, "report.html")
            r = Report(path)
            result = r.generate(out)
            assert os.path.exists(out)
            assert result == out

    def test_generate_default_filename(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            csv_path = os.path.join(tmpdir, "sales.csv")
            with open(csv_path, "w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=["a", "b"])
                writer.writeheader()
                writer.writerow({"a": "1", "b": "2"})
            r = Report(csv_path)
            out = r.generate()
            assert out.endswith("sales_report.html")

    def test_generate_convenience_function(self):
        path = write_csv(SAMPLE_ROWS, SAMPLE_HEADERS)
        with tempfile.TemporaryDirectory() as tmpdir:
            out = os.path.join(tmpdir, "out.html")
            result = generate(path, out)
            assert os.path.exists(result)

    def test_summary_property(self):
        path = write_csv(SAMPLE_ROWS, SAMPLE_HEADERS)
        r = Report(path)
        s = r.summary
        assert s["rows"] == 5
        assert s["columns"] == 4
        assert "age" in s["numeric_columns"]
        assert "name" in s["text_columns"]
