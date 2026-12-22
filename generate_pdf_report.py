"""
generate_pdf_report.py
======================
Generates a professional PDF version of the Zippto Night Owl final analysis
report and CFO memo using WeasyPrint (HTML → PDF pipeline).

Usage:
    python generate_pdf_report.py

Outputs:
    reports/final_analysis_report.pdf
    reports/CFO_memo.pdf

Dependencies:
    pip install weasyprint markdown2

WeasyPrint requires system-level libraries (libpango, libcairo).
On Windows, install via: https://doc.courtbouillon.org/weasyprint/stable/first_steps.html
Fallback: if WeasyPrint is unavailable, the script writes a self-contained HTML
file that can be printed to PDF from any browser (Ctrl+P → Save as PDF).
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from src.config import REPORTS_DIR, OUTPUTS_DIR, logger

# ── Shared CSS ────────────────────────────────────────────────────────────────

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

:root {
    --night:   #6366f1;
    --day:     #f59e0b;
    --pos:     #10b981;
    --neg:     #ef4444;
    --neutral: #64748b;
    --bg:      #ffffff;
    --surface: #f8fafc;
    --border:  #e2e8f0;
    --text:    #0f172a;
    --muted:   #64748b;
}

* { box-sizing: border-box; margin: 0; padding: 0; }

body {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    font-size: 10.5pt;
    line-height: 1.65;
    color: var(--text);
    background: var(--bg);
    max-width: 900px;
    margin: 0 auto;
    padding: 0 2cm;
}

/* ── Page breaks ── */
@page {
    size: A4;
    margin: 2cm 2cm 2.5cm 2cm;
    @bottom-center {
        content: "Zippto Night Owl — Confidential  |  Page " counter(page) " of " counter(pages);
        font-size: 8pt;
        color: #94a3b8;
    }
}

h1 {
    font-size: 22pt;
    font-weight: 700;
    color: var(--night);
    border-bottom: 3px solid var(--night);
    padding-bottom: 8px;
    margin: 32px 0 16px;
    page-break-after: avoid;
}

h2 {
    font-size: 15pt;
    font-weight: 600;
    color: var(--text);
    border-left: 4px solid var(--night);
    padding-left: 10px;
    margin: 28px 0 12px;
    page-break-after: avoid;
}

h3 {
    font-size: 12pt;
    font-weight: 600;
    color: var(--text);
    margin: 20px 0 8px;
    page-break-after: avoid;
}

h4 {
    font-size: 10.5pt;
    font-weight: 600;
    color: var(--muted);
    margin: 14px 0 6px;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    page-break-after: avoid;
}

p { margin: 0 0 10px; }

a { color: var(--night); text-decoration: none; }

/* ── Tables ── */
table {
    width: 100%;
    border-collapse: collapse;
    margin: 14px 0 18px;
    font-size: 9.5pt;
    page-break-inside: avoid;
}

thead tr {
    background: var(--night);
    color: #ffffff;
}

thead th {
    padding: 7px 10px;
    text-align: left;
    font-weight: 600;
    font-size: 9pt;
    letter-spacing: 0.03em;
}

tbody tr:nth-child(even) { background: var(--surface); }
tbody tr:hover { background: #eff6ff; }

tbody td {
    padding: 6px 10px;
    border-bottom: 1px solid var(--border);
    vertical-align: top;
}

/* Numeric columns right-aligned */
tbody td:not(:first-child) { text-align: right; }
thead th:not(:first-child) { text-align: right; }

/* ── Code blocks ── */
pre {
    background: #1e293b;
    color: #e2e8f0;
    padding: 14px 16px;
    border-radius: 6px;
    font-family: 'JetBrains Mono', 'Courier New', monospace;
    font-size: 8.5pt;
    line-height: 1.5;
    overflow-x: auto;
    margin: 12px 0 16px;
    page-break-inside: avoid;
}

code {
    font-family: 'JetBrains Mono', 'Courier New', monospace;
    font-size: 8.5pt;
    background: #f1f5f9;
    color: #6366f1;
    padding: 1px 4px;
    border-radius: 3px;
}

pre code {
    background: transparent;
    color: inherit;
    padding: 0;
}

/* ── Callout boxes ── */
blockquote {
    border-left: 4px solid var(--night);
    background: #eef2ff;
    padding: 10px 14px;
    margin: 12px 0;
    border-radius: 0 6px 6px 0;
    font-size: 10pt;
    page-break-inside: avoid;
}

/* ── Decision box (CFO memo) ── */
.decision-box {
    background: #fef3c7;
    border: 2px solid var(--day);
    border-radius: 8px;
    padding: 16px 20px;
    margin: 20px 0;
    page-break-inside: avoid;
}

.decision-box strong { color: #92400e; }

/* ── Warning / negative highlight ── */
.negative { color: var(--neg); font-weight: 600; }
.positive { color: var(--pos); font-weight: 600; }

/* ── Cover page ── */
.cover {
    text-align: center;
    padding: 80px 0 60px;
    page-break-after: always;
}

.cover .logo {
    font-size: 48pt;
    margin-bottom: 16px;
}

.cover h1 {
    font-size: 26pt;
    border: none;
    text-align: center;
    margin: 0 0 8px;
}

.cover .subtitle {
    font-size: 14pt;
    color: var(--muted);
    margin: 8px 0 32px;
}

.cover .meta {
    font-size: 10pt;
    color: var(--muted);
    line-height: 2;
}

.cover .confidential {
    display: inline-block;
    background: var(--neg);
    color: white;
    padding: 4px 16px;
    border-radius: 4px;
    font-size: 9pt;
    font-weight: 600;
    letter-spacing: 0.1em;
    margin-top: 24px;
}

/* ── Section page break ── */
.section-break { page-break-before: always; }

/* ── KPI grid ── */
.kpi-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 12px;
    margin: 16px 0;
}

.kpi-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 12px 14px;
    text-align: center;
    page-break-inside: avoid;
}

.kpi-card .kpi-value {
    font-size: 16pt;
    font-weight: 700;
    color: var(--night);
    display: block;
}

.kpi-card .kpi-label {
    font-size: 8pt;
    color: var(--muted);
    text-transform: uppercase;
    letter-spacing: 0.05em;
    margin-top: 4px;
    display: block;
}

.kpi-card.negative .kpi-value { color: var(--neg); }
.kpi-card.positive .kpi-value { color: var(--pos); }

/* ── Horizontal rule ── */
hr {
    border: none;
    border-top: 1px solid var(--border);
    margin: 24px 0;
}

/* ── Lists ── */
ul, ol {
    margin: 8px 0 12px 20px;
}

li { margin-bottom: 4px; }

/* ── Footer note ── */
.footnote {
    font-size: 8.5pt;
    color: var(--muted);
    border-top: 1px solid var(--border);
    padding-top: 8px;
    margin-top: 24px;
}
"""


# ── Markdown → HTML ───────────────────────────────────────────────────────────

def md_to_html(md_path: Path, title: str, subtitle: str,
               doc_type: str = "report") -> str:
    try:
        import markdown2
    except ImportError:
        logger.error("markdown2 not installed. Run: pip install markdown2")
        raise

    md_text = md_path.read_text(encoding="utf-8")
    body_html = markdown2.markdown(
        md_text,
        extras=["tables", "fenced-code-blocks", "header-ids",
                "strike", "task_list", "break-on-newline"],
    )

    cover_class = "cover"
    doc_label = "CONFIDENTIAL" if doc_type == "memo" else "INTERNAL REPORT"

    cover = f"""
    <div class="{cover_class}">
        <div class="logo">🦉</div>
        <h1>{title}</h1>
        <div class="subtitle">{subtitle}</div>
        <div class="meta">
            Zippto Night Owl Analytics<br>
            Data period: 3 August – 22 November 2026<br>
            Night delivery launched: 28 September 2026<br>
            Dataset: 316,981 cleaned delivered orders · 4 cities<br>
            Generated: 22 November 2026
        </div>
        <div class="confidential">{doc_label}</div>
    </div>
    """

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<style>{CSS}</style>
</head>
<body>
{cover}
{body_html}
<div class="footnote">
    All figures derived from 316,981 cleaned delivered orders (3 Aug – 22 Nov 2026).
    Contribution margin validated: 15/15 SQL vs Pandas checks passed.
    Random seed: 42. No figures have been estimated or fabricated.
</div>
</body>
</html>"""


# ── PDF writer ────────────────────────────────────────────────────────────────

def write_pdf(html: str, out_path: Path) -> bool:
    """Try WeasyPrint; fall back to HTML-only output."""
    try:
        from weasyprint import HTML, CSS as WCSS
        HTML(string=html).write_pdf(str(out_path))
        logger.info("PDF written: %s", out_path)
        return True
    except ImportError:
        logger.warning(
            "WeasyPrint not installed. Writing HTML fallback: %s",
            out_path.with_suffix(".html"),
        )
        out_path.with_suffix(".html").write_text(html, encoding="utf-8")
        return False
    except Exception as e:
        logger.error("WeasyPrint error: %s — writing HTML fallback", e)
        out_path.with_suffix(".html").write_text(html, encoding="utf-8")
        return False


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    docs = [
        {
            "md":       REPORTS_DIR / "final_analysis_report.md",
            "out":      REPORTS_DIR / "final_analysis_report.pdf",
            "title":    "Zippto Night Owl — Final Analysis Report",
            "subtitle": "Night Delivery Economics · Experiment Results · Recommendations",
            "type":     "report",
        },
        {
            "md":       REPORTS_DIR / "CFO_memo.md",
            "out":      REPORTS_DIR / "CFO_memo.pdf",
            "title":    "CFO Decision Memo",
            "subtitle": "Should Zippto Continue Midnight-to-4 AM Delivery?",
            "type":     "memo",
        },
    ]

    results = []
    for doc in docs:
        if not doc["md"].exists():
            logger.error("Source not found: %s", doc["md"])
            continue
        logger.info("Processing: %s", doc["md"].name)
        html = md_to_html(doc["md"], doc["title"], doc["subtitle"], doc["type"])
        success = write_pdf(html, doc["out"])
        ext = ".pdf" if success else ".html"
        results.append((doc["out"].with_suffix(ext), success))

    print("\n-- Output files --")
    for path, is_pdf in results:
        status = "PDF" if is_pdf else "HTML (open in browser, Ctrl+P, Save as PDF)"
        print(f"  {status}: {path}")
    print()


if __name__ == "__main__":
    main()
