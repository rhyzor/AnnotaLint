from __future__ import annotations

import html
import json
from pathlib import Path

from annotalint.models import AuditReport


def render_json(report: AuditReport) -> str:
    return json.dumps(report.to_dict(), ensure_ascii=False, indent=2)


def render_text(report: AuditReport) -> str:
    lines = [
        f"AnnotaLint audit: {report.spec_name}",
        "=" * (18 + len(report.spec_name)),
        f"{report.error_count} error(s), {report.warning_count} warning(s), "
        f"{report.info_count} info message(s)",
    ]
    if report.dataset:
        lines.extend([
            "",
            f"Dataset: {report.dataset.path}",
            f"Rows: {report.dataset.rows}",
            f"Empty text rows: {report.dataset.empty_text_rows}",
        ])
        if report.dataset.label_counts:
            lines.append("Label counts:")
            for label, count in report.dataset.label_counts.items():
                lines.append(f"  - {label}: {count}")

    if not report.diagnostics:
        lines.extend(["", "No issues found. Remember: automated checks cannot prove that guidelines are unambiguous."])
    else:
        for item in report.diagnostics:
            lines.extend([
                "",
                f"[{item.severity.upper()}] {item.code} at {item.location}",
                f"  {item.message}",
                f"  Suggestion: {item.suggestion}",
            ])
    return "\n".join(lines)


def render_html(report: AuditReport) -> str:
    diagnostics = []
    for item in report.diagnostics:
        diagnostics.append(
            "<tr>"
            f"<td><span class='severity {html.escape(item.severity)}'>{html.escape(item.severity)}</span></td>"
            f"<td><code>{html.escape(item.code)}</code></td>"
            f"<td>{html.escape(item.location)}</td>"
            f"<td><strong>{html.escape(item.message)}</strong><br>{html.escape(item.suggestion)}</td>"
            "</tr>"
        )
    dataset_section = ""
    if report.dataset:
        counts = "".join(
            f"<li>{html.escape(name)}: <strong>{count}</strong></li>"
            for name, count in report.dataset.label_counts.items()
        )
        dataset_section = (
            "<section class='panel'><h2>Dataset</h2>"
            f"<p>{html.escape(report.dataset.path)} · {report.dataset.rows} rows · "
            f"{report.dataset.empty_text_rows} empty text rows</p>"
            f"<ul>{counts}</ul></section>"
        )
    rows = "".join(diagnostics) or "<tr><td colspan='4'>No issues found.</td></tr>"
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>AnnotaLint report · {html.escape(report.spec_name)}</title>
<style>
:root{{font-family:Inter,ui-sans-serif,system-ui,-apple-system,sans-serif;color:#1f2937;background:#f6f7fb}}
body{{max-width:1100px;margin:40px auto;padding:0 20px}}h1{{margin-bottom:6px}}.muted{{color:#64748b}}
.panel{{background:white;border:1px solid #e5e7eb;border-radius:12px;padding:20px;margin:20px 0}}
.metrics{{display:flex;gap:12px;flex-wrap:wrap}}.metric{{background:white;border:1px solid #e5e7eb;border-radius:10px;padding:14px 18px;min-width:110px}}
.metric strong{{display:block;font-size:26px}}table{{width:100%;border-collapse:collapse;background:white}}th,td{{text-align:left;padding:13px;border-bottom:1px solid #e5e7eb;vertical-align:top}}th{{background:#f8fafc}}
.severity{{display:inline-block;padding:3px 8px;border-radius:20px;font-size:12px;font-weight:700;text-transform:uppercase}}
.error{{background:#fee2e2;color:#991b1b}}.warning{{background:#fef3c7;color:#92400e}}.info{{background:#dbeafe;color:#1e40af}}
footer{{color:#64748b;font-size:13px;margin:24px 0}}
</style></head><body>
<h1>AnnotaLint audit</h1><p class="muted">{html.escape(report.spec_name)}</p>
<div class="metrics"><div class="metric"><strong>{report.error_count}</strong>Errors</div>
<div class="metric"><strong>{report.warning_count}</strong>Warnings</div><div class="metric"><strong>{report.info_count}</strong>Info</div></div>
{dataset_section}
<section class="panel"><h2>Diagnostics</h2><table><thead><tr><th>Severity</th><th>Code</th><th>Location</th><th>Finding and suggestion</th></tr></thead><tbody>{rows}</tbody></table></section>
<footer>Lexical overlap and other automated checks are heuristics. Review findings before changing annotation policy.</footer>
</body></html>"""


def write_report(content: str, output: str | Path) -> None:
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
