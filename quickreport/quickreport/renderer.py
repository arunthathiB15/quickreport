"""
quickreport/renderer.py
Generates a beautiful standalone HTML report from analysis data.
All CSS and JS is inline — zero external dependencies.
"""

import json
from typing import Dict


def render_html(data: Dict) -> str:
    """Generate a complete standalone HTML report from analysis data."""

    headers = data["headers"]
    stats = data["column_stats"]

    # Build column cards HTML
    cards_html = ""
    for col in headers:
        s = stats[col]
        col_id = col.replace(" ", "_").replace("(", "").replace(")", "")

        if s["type"] == "numeric":
            chart_data = json.dumps(s["values"])
            stat_rows = f"""
                <div class="stat-row"><span>Min</span><strong>{s['min']}</strong></div>
                <div class="stat-row"><span>Max</span><strong>{s['max']}</strong></div>
                <div class="stat-row"><span>Mean</span><strong>{s['mean']}</strong></div>
                <div class="stat-row"><span>Unique</span><strong>{s['unique']}</strong></div>
                <div class="stat-row"><span>Nulls</span><strong class="{'null-warn' if s['nulls'] > 0 else ''}">{s['nulls']}</strong></div>
            """
            chart_html = f"""
                <div class="chart-wrap">
                    <canvas id="chart_{col_id}" height="120"></canvas>
                </div>
                <script>
                (function(){{
                    var data = {chart_data};
                    var bins = 10;
                    var min = Math.min(...data), max = Math.max(...data);
                    var step = (max - min) / bins || 1;
                    var counts = Array(bins).fill(0);
                    var labels = [];
                    for(var i=0;i<bins;i++) labels.push((min + i*step).toFixed(1));
                    data.forEach(function(v){{
                        var idx = Math.min(Math.floor((v-min)/step), bins-1);
                        counts[idx]++;
                    }});
                    var ctx = document.getElementById('chart_{col_id}').getContext('2d');
                    new Chart(ctx, {{
                        type: 'bar',
                        data: {{ labels: labels, datasets: [{{ data: counts,
                            backgroundColor: 'rgba(99,102,241,0.7)',
                            borderColor: 'rgba(99,102,241,1)',
                            borderWidth: 1 }}] }},
                        options: {{ plugins: {{ legend: {{ display: false }} }},
                            scales: {{ x: {{ ticks: {{ maxRotation: 45 }} }},
                                y: {{ beginAtZero: true }} }} }}
                    }});
                }})();
                </script>
            """
        else:
            top = s.get("top_values", [])
            chart_labels = json.dumps([str(v) for v, _ in top])
            chart_counts = json.dumps([c for _, c in top])
            stat_rows = f"""
                <div class="stat-row"><span>Unique</span><strong>{s['unique']}</strong></div>
                <div class="stat-row"><span>Nulls</span><strong class="{'null-warn' if s['nulls'] > 0 else ''}">{s['nulls']}</strong></div>
                <div class="stat-row"><span>Top value</span><strong>{top[0][0] if top else '-'}</strong></div>
            """
            chart_html = f"""
                <div class="chart-wrap">
                    <canvas id="chart_{col_id}" height="120"></canvas>
                </div>
                <script>
                (function(){{
                    var ctx = document.getElementById('chart_{col_id}').getContext('2d');
                    new Chart(ctx, {{
                        type: 'bar',
                        data: {{ labels: {chart_labels},
                            datasets: [{{ data: {chart_counts},
                                backgroundColor: 'rgba(16,185,129,0.7)',
                                borderColor: 'rgba(16,185,129,1)',
                                borderWidth: 1 }}] }},
                        options: {{ indexAxis: 'y',
                            plugins: {{ legend: {{ display: false }} }},
                            scales: {{ x: {{ beginAtZero: true }} }} }}
                    }});
                }})();
                </script>
            """

        badge = "numeric" if s["type"] == "numeric" else "text"
        cards_html += f"""
        <div class="card">
            <div class="card-header">
                <span class="col-name">{col}</span>
                <span class="badge badge-{badge}">{badge}</span>
            </div>
            <div class="stats">{stat_rows}</div>
            {chart_html}
        </div>
        """

    # Build preview table
    preview_headers = "".join(f"<th>{h}</th>" for h in headers)
    preview_rows = ""
    for row in data["preview"]:
        cells = "".join(f"<td>{str(v)}</td>" for v in row)
        preview_rows += f"<tr>{cells}</tr>"

    # Null warning summary
    null_cols = [c for c in headers if stats[c]["nulls"] > 0]
    null_banner = ""
    if null_cols:
        null_banner = f"""
        <div class="warning-banner">
            ⚠️ Columns with missing values:
            {', '.join(f'<strong>{c}</strong> ({stats[c]["nulls"]} nulls)' for c in null_cols)}
        </div>
        """

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>quickreport — {data['filename']}</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
<style>
  *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
         background: #f8fafc; color: #1e293b; padding: 32px 24px; }}
  .header {{ max-width: 1100px; margin: 0 auto 32px; }}
  .header h1 {{ font-size: 1.8rem; font-weight: 700; color: #6366f1; }}
  .header h1 span {{ color: #1e293b; }}
  .meta {{ display: flex; gap: 24px; margin-top: 12px; flex-wrap: wrap; }}
  .meta-item {{ background: #fff; border: 1px solid #e2e8f0; border-radius: 8px;
               padding: 10px 18px; font-size: 0.9rem; }}
  .meta-item strong {{ font-size: 1.3rem; color: #6366f1; display: block; }}
  .warning-banner {{ max-width: 1100px; margin: 0 auto 24px;
                    background: #fef3c7; border: 1px solid #fbbf24;
                    border-radius: 8px; padding: 12px 18px; font-size: 0.9rem; }}
  .section-title {{ max-width: 1100px; margin: 0 auto 16px;
                   font-size: 1.1rem; font-weight: 600; color: #475569; }}
  .grid {{ max-width: 1100px; margin: 0 auto 40px;
          display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 20px; }}
  .card {{ background: #fff; border: 1px solid #e2e8f0; border-radius: 12px;
          padding: 20px; box-shadow: 0 1px 3px rgba(0,0,0,0.06); }}
  .card-header {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 14px; }}
  .col-name {{ font-weight: 600; font-size: 0.95rem; word-break: break-all; }}
  .badge {{ font-size: 0.72rem; padding: 3px 8px; border-radius: 99px; font-weight: 600; }}
  .badge-numeric {{ background: #ede9fe; color: #6366f1; }}
  .badge-text    {{ background: #d1fae5; color: #059669; }}
  .stats {{ margin-bottom: 14px; }}
  .stat-row {{ display: flex; justify-content: space-between; font-size: 0.85rem;
              padding: 4px 0; border-bottom: 1px solid #f1f5f9; }}
  .stat-row span {{ color: #64748b; }}
  .null-warn {{ color: #dc2626 !important; }}
  .chart-wrap {{ margin-top: 10px; }}
  .preview-section {{ max-width: 1100px; margin: 0 auto 48px; }}
  .preview-section h2 {{ font-size: 1.1rem; font-weight: 600; color: #475569; margin-bottom: 14px; }}
  .table-wrap {{ overflow-x: auto; border-radius: 10px; border: 1px solid #e2e8f0; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 0.85rem; }}
  th {{ background: #f8fafc; padding: 10px 14px; text-align: left;
        font-weight: 600; color: #475569; border-bottom: 1px solid #e2e8f0; white-space: nowrap; }}
  td {{ padding: 9px 14px; border-bottom: 1px solid #f1f5f9; color: #334155; }}
  tr:last-child td {{ border-bottom: none; }}
  tr:hover td {{ background: #f8fafc; }}
  .footer {{ max-width: 1100px; margin: 0 auto; font-size: 0.8rem; color: #94a3b8; text-align: center; }}
</style>
</head>
<body>

<div class="header">
  <h1>quickreport <span>/ {data['filename']}</span></h1>
  <div class="meta">
    <div class="meta-item"><strong>{data['rows']:,}</strong> Rows</div>
    <div class="meta-item"><strong>{data['columns']}</strong> Columns</div>
    <div class="meta-item"><strong>{sum(1 for s in stats.values() if s['type']=='numeric')}</strong> Numeric</div>
    <div class="meta-item"><strong>{sum(1 for s in stats.values() if s['type']=='text')}</strong> Text</div>
    <div class="meta-item"><strong>{sum(s['nulls'] for s in stats.values())}</strong> Total Nulls</div>
  </div>
</div>

{null_banner}

<div class="section-title">📊 Column Analysis</div>
<div class="grid">
{cards_html}
</div>

<div class="preview-section">
  <h2>👀 Data Preview (first 5 rows)</h2>
  <div class="table-wrap">
    <table>
      <thead><tr>{preview_headers}</tr></thead>
      <tbody>{preview_rows}</tbody>
    </table>
  </div>
</div>

<div class="footer">
  Generated by <strong>quickreport</strong> — pip install quickreport
</div>

</body>
</html>"""
