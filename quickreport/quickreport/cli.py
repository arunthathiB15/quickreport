"""
quickreport/cli.py
CLI entry point — 'quickreport' command.
"""

import os
import sys

HELP = """
📊 quickreport — instantly turn any CSV into a beautiful HTML report

Usage:
  quickreport <csvfile> [output] [options]

Arguments:
  csvfile           Path to the CSV file
  output            Output HTML file (default: <csvfile>_report.html)

Options:
  --no-open         Don't auto-open the report in browser
  -h, --help        Show this help message

Examples:
  quickreport sales.csv
  quickreport data.csv report.html
  quickreport sales.csv --no-open
"""


def main():
    args = sys.argv[1:]

    if not args or args[0] in ("-h", "--help"):
        print(HELP)
        return

    csv_path = args[0]
    output_path = None
    auto_open = True

    for arg in args[1:]:
        if arg == "--no-open":
            auto_open = False
        elif not arg.startswith("--"):
            output_path = arg

    if not os.path.exists(csv_path):
        print(f"❌ File not found: {csv_path}")
        sys.exit(1)

    if not csv_path.lower().endswith(".csv"):
        print(f"⚠️  Warning: file doesn't have .csv extension")

    print(f"\n📊 quickreport\n")
    print(f"  📄 Reading: {csv_path}")

    try:
        from quickreport.report import Report
        r = Report(csv_path)
        out = r.generate(output_path)

        print(f"  ✅ Report generated: {out}")
        print(f"  📊 {r._data['rows']} rows × {r._data['columns']} columns")

        nulls = sum(r._data["column_stats"][c]["nulls"] for c in r._data["headers"])
        if nulls:
            print(f"  ⚠️  {nulls} missing value(s) detected")

        print(f"\n  🌐 Open in browser: {os.path.abspath(out)}\n")

        if auto_open:
            import webbrowser
            webbrowser.open(f"file://{os.path.abspath(out)}")

    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
