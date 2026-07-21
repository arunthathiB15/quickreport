"""
quickreport — instantly turn any CSV into a beautiful HTML report.

Usage:
    from quickreport import Report, generate

    # Library
    r = Report("sales.csv")
    r.generate("report.html")

    # One-liner
    generate("data.csv", "output.html")

    # CLI
    $ quickreport sales.csv
"""

from quickreport.report import Report, generate

__version__ = "0.1.0"
__all__ = ["Report", "generate"]
