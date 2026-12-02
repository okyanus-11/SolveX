"""Build a self-contained, escaped HTML document for PDF export."""

from __future__ import annotations

from html import escape
from pathlib import Path

from solvex.core.models import SolveOutcome


def build_solution_html(outcome: SolveOutcome) -> str:
    """Render the question, answer, working, and verification as safe HTML."""

    question = escape(outcome.question.raw_text)
    answer = escape(outcome.solution.final_answer.display)
    status = escape(outcome.solution.verification.status.label)
    verification_method = escape(outcome.solution.verification.method or "No independent check ran")
    sections: list[str] = []
    for section in outcome.explanation.sections:
        parts = [f"<h2>{escape(section.title)}</h2>"]
        if section.body:
            parts.append(f"<p>{escape(section.body)}</p>")
        for step in section.steps:
            parts.append(f"<h3>{escape(step.title)}</h3>")
            if step.detail:
                parts.append(f"<p>{escape(step.detail)}</p>")
            if step.expression:
                parts.append(f"<pre>{escape(step.expression)}</pre>")
        sections.append("\n".join(parts))

    assumptions = "".join(f"<li>{escape(item)}</li>" for item in outcome.solution.assumptions)
    sources = "".join(f"<li>{escape(item)}</li>" for item in outcome.solution.sources)
    warnings = ""
    if outcome.solution.warnings:
        warnings = (
            "<h2>Notes and limitations</h2><ul>"
            + "".join(f"<li>{escape(item)}</li>" for item in outcome.solution.warnings)
            + "</ul>"
        )

    checks = "".join(
        f"<li><strong>{escape(check.name)}</strong>: {escape(check.outcome.value)}"
        + (f" — {escape(check.detail)}" if check.detail else "")
        + "</li>"
        for check in outcome.solution.verification.checks
    )
    verification_notes = "".join(
        f"<li>{escape(note)}</li>" for note in outcome.solution.verification.notes
    )
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>SOLVEX solution</title>
<style>
body {{ font-family: "Segoe UI", Arial, sans-serif; color: #182522; margin: 36px; }}
h1 {{ color: #0f766e; font-size: 24pt; }}
h2 {{ margin-top: 22px; color: #174b45; font-size: 14pt; }}
h3 {{ margin-bottom: 4px; font-size: 11pt; }}
p, li {{ font-size: 10pt; line-height: 1.45; }}
pre {{ background: #f3f6f4; padding: 9px; white-space: pre-wrap; font-size: 10pt; }}
.answer {{ border-left: 4px solid #0f766e; padding: 12px; background: #eef7f4; }}
.muted {{ color: #52635e; font-size: 9pt; }}
</style>
</head>
<body>
<h1>SOLVEX · Solution report</h1>
<h2>Question</h2><p>{question}</p>
<h2>Final answer</h2><div class="answer"><strong>{answer}</strong></div>
<p class="muted">Verification: {status} · {verification_method}</p>
{"".join(sections)}
<h2>Verification details</h2>
<ul>{checks}{verification_notes}</ul>
{"<h2>Assumptions</h2><ul>" + assumptions + "</ul>" if assumptions else ""}
{"<h2>Sources</h2><ul>" + sources + "</ul>" if sources else ""}
{warnings}
<p class="muted">Generated locally by SOLVEX. A verification status describes only the checks shown
above.</p>
</body>
</html>"""


def write_solution_pdf(outcome: SolveOutcome, path: str | Path) -> None:
    """Write a complete solution report to a local PDF file."""

    from PySide6.QtGui import QTextDocument
    from PySide6.QtPrintSupport import QPrinter

    output = Path(path)
    printer = QPrinter(QPrinter.PrinterMode.HighResolution)
    printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
    printer.setOutputFileName(str(output))
    document = QTextDocument()
    document.setHtml(build_solution_html(outcome))
    document.print_(printer)
    if not output.is_file() or output.stat().st_size == 0:
        raise OSError("The PDF file was not created.")
