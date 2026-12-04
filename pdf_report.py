"""PDF report generation helper for ExamPrep AI using ReportLab."""

from __future__ import annotations

from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer


_EMOJI_REPLACEMENTS = {
    "🔴": "[HIGH]",
    "🟡": "[MEDIUM]",
    "🟢": "[LOW]",
    "⚪": "[NONE]",
    "📚": "",
    "📄": "",
    "🎯": "",
    "🏆": "",
    "📊": "",
    "📅": "",
    "🎓": "",
}


def _sanitize_pdf_line(line: str) -> str:
    """Replace unsupported glyphs and escape XML characters for ReportLab."""
    cleaned = line
    for symbol, replacement in _EMOJI_REPLACEMENTS.items():
        cleaned = cleaned.replace(symbol, replacement)
    return escape(cleaned.strip())


def create_pdf_report(report_lines: list[str] | str) -> BytesIO:
    """Render analysis report lines into a downloadable PDF byte buffer."""
    lines = report_lines.split("\n") if isinstance(report_lines, str) else list(report_lines)

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer)
    styles = getSampleStyleSheet()
    title_style = styles["Heading1"]
    heading_style = styles["Heading2"]
    body_style = styles["Normal"]

    story = []
    for idx, raw_line in enumerate(lines):
        stripped = raw_line.strip()
        if not stripped:
            story.append(Spacer(1, 8))
            continue

        safe_text = _sanitize_pdf_line(stripped)
        if idx == 0:
            story.append(Paragraph(safe_text, title_style))
            story.append(Spacer(1, 10))
        elif stripped.isupper() and len(stripped) > 3:
            story.append(Paragraph(safe_text, heading_style))
            story.append(Spacer(1, 6))
        else:
            story.append(Paragraph(safe_text, body_style))
            story.append(Spacer(1, 5))

    doc.build(story)
    buffer.seek(0)
    return buffer
