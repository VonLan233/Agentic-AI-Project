"""Generate Word (DOCX) documents from analysis results."""

import io
import logging
from datetime import datetime

from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

logger = logging.getLogger(__name__)

LANGUAGE_LABELS = {
    "en": "English",
    "zh": "中文 (Chinese)",
    "ms": "Bahasa Melayu (Malay)",
}


def _strip_inline_md(text: str) -> str:
    """Remove inline markdown formatting from text."""
    import re
    # Links: [text](url) → text
    text = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', text)
    # Bold: **text** or __text__
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
    text = re.sub(r'__(.+?)__', r'\1', text)
    # Italic: *text* or _text_
    text = re.sub(r'\*(.+?)\*', r'\1', text)
    text = re.sub(r'(?<!\w)_(.+?)_(?!\w)', r'\1', text)
    # Inline code: `code`
    text = re.sub(r'`([^`]+)`', r'\1', text)
    return text


def _render_markdown_to_word(doc: Document, markdown_text: str):
    """Markdown-to-Word renderer for translated content.

    Handles: headings, bullets, numbered lists, tables, blockquotes,
    horizontal rules, and inline formatting.
    """
    import re
    for line in markdown_text.split("\n"):
        stripped = line.strip()
        if not stripped:
            continue
        # Table separator lines — skip
        if re.match(r'^\|[\s\-:|]+\|$', stripped):
            continue
        # Horizontal rule — skip (or add empty paragraph for spacing)
        if re.match(r'^-{3,}$', stripped) or re.match(r'^\*{3,}$', stripped):
            continue
        if stripped.startswith("#### "):
            doc.add_heading(_strip_inline_md(stripped[5:]), level=4)
        elif stripped.startswith("### "):
            doc.add_heading(_strip_inline_md(stripped[4:]), level=3)
        elif stripped.startswith("## "):
            doc.add_heading(_strip_inline_md(stripped[3:]), level=2)
        elif stripped.startswith("# "):
            doc.add_heading(_strip_inline_md(stripped[2:]), level=1)
        elif stripped.startswith("- ") or stripped.startswith("* "):
            doc.add_paragraph(_strip_inline_md(stripped[2:]), style='List Bullet')
        elif re.match(r'^\d+\.\s', stripped):
            # Numbered list
            text = re.sub(r'^\d+\.\s', '', stripped)
            doc.add_paragraph(_strip_inline_md(text), style='List Number')
        elif stripped.startswith("> "):
            # Blockquote — use indented paragraph
            p = doc.add_paragraph(_strip_inline_md(stripped[2:]))
            p.paragraph_format.left_indent = Pt(36)
        elif stripped.startswith("|") and stripped.endswith("|"):
            # Table data row — render columns separated by tabs
            cols = [_strip_inline_md(c.strip()) for c in stripped.strip("|").split("|")]
            doc.add_paragraph("\t".join(cols))
        else:
            doc.add_paragraph(_strip_inline_md(stripped))


def generate_word_report(session_data: dict, report_type: str = "full", language: str = "en") -> io.BytesIO:
    """Generate a Word document from session data.

    Args:
        session_data: Full session data dict with requirements, quality_report, etc.
        report_type: "full" for complete SRS, "summary" for requirements list only.
        language: Output language code ("en", "zh", "ms").

    Returns:
        BytesIO buffer containing the DOCX file.
    """
    doc = Document()

    # -- Styles --
    style = doc.styles['Normal']
    style.font.name = 'Calibri'
    style.font.size = Pt(11)

    requirements = session_data.get("requirements", [])
    quality_report = session_data.get("quality_report", {})
    quality_score = session_data.get("quality_score", 0)
    questions = session_data.get("supplementary_questions", [])

    # -- Cover --
    doc.add_paragraph()
    title = doc.add_heading("Software Requirements Specification", level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    meta = doc.add_paragraph()
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    meta.add_run(f"\nQuality Score: {round(quality_score * 100)}%\n").bold = True
    meta.add_run(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")
    meta.add_run(f"Total Requirements: {len(requirements)}\n")
    lang_label = LANGUAGE_LABELS.get(language, language)
    meta.add_run(f"Language: {lang_label}\n")

    doc.add_page_break()

    # For non-English languages, use the translated report if available
    if language != "en":
        translated = session_data.get("report_translated", "")
        if translated:
            _render_markdown_to_word(doc, translated)
            buffer = io.BytesIO()
            doc.save(buffer)
            buffer.seek(0)
            logger.info("Generated Word document (translated, %d bytes)", buffer.getbuffer().nbytes)
            return buffer

    # -- Table of Contents placeholder --
    if report_type == "full":
        doc.add_heading("Table of Contents", level=1)
        doc.add_paragraph("(Update field to generate TOC in Word)")
        doc.add_page_break()

    # -- Requirements by Category --
    doc.add_heading("Requirements", level=1)

    categories = {}
    for req in requirements:
        cat = req.get("category", "Uncategorized") or "Uncategorized"
        categories.setdefault(cat, []).append(req)

    for cat_name, cat_reqs in categories.items():
        doc.add_heading(cat_name.replace("_", " ").title(), level=2)

        for req in cat_reqs:
            # Requirement header
            p = doc.add_paragraph()
            run = p.add_run(f'{req.get("req_id", "")} — {req.get("title", "")}')
            run.bold = True
            run.font.size = Pt(12)

            # Badges
            badges = []
            if req.get("type"):
                badges.append(f'Type: {req["type"]}')
            if req.get("priority"):
                badges.append(f'Priority: {req["priority"]}')
            if badges:
                doc.add_paragraph(" | ".join(badges)).paragraph_format.space_before = Pt(2)

            # Description
            if req.get("description"):
                doc.add_paragraph(req["description"])

            # Acceptance Criteria
            criteria = req.get("acceptance_criteria", [])
            if criteria:
                doc.add_paragraph("Acceptance Criteria:", style='List Bullet')
                for c in criteria:
                    doc.add_paragraph(c, style='List Bullet 2')

            doc.add_paragraph()  # spacing

    if report_type == "full":
        # -- Quality Report --
        doc.add_page_break()
        doc.add_heading("Quality Report", level=1)

        # Summary table
        table = doc.add_table(rows=5, cols=2)
        table.style = 'Light Shading Accent 1'

        cells = [
            ("Total Requirements", str(quality_report.get("total_requirements", len(requirements)))),
            ("Total Issues", str(quality_report.get("total_issues", 0))),
            ("Errors", str(quality_report.get("errors", 0))),
            ("Warnings", str(quality_report.get("warnings", 0))),
            ("Quality Score", f'{round(quality_score * 100)}%'),
        ]
        for i, (label, value) in enumerate(cells):
            table.rows[i].cells[0].text = label
            table.rows[i].cells[1].text = value

        # Issues by type
        issues_by_type = quality_report.get("issues_by_type", {})
        if issues_by_type:
            doc.add_heading("Issues by Type", level=2)
            for issue_type, count in issues_by_type.items():
                doc.add_paragraph(f"{issue_type.title()}: {count}", style='List Bullet')

        # All issues detail
        all_issues = quality_report.get("all_issues", [])
        if all_issues:
            doc.add_heading("Issue Details", level=2)
            issue_table = doc.add_table(rows=1, cols=5)
            issue_table.style = 'Light Shading Accent 1'
            hdr = issue_table.rows[0].cells
            hdr[0].text = "Req ID"
            hdr[1].text = "Type"
            hdr[2].text = "Severity"
            hdr[3].text = "Description"
            hdr[4].text = "Suggestion"

            for issue in all_issues:
                row = issue_table.add_row().cells
                row[0].text = issue.get("req_id", "")
                row[1].text = issue.get("issue_type", "")
                row[2].text = issue.get("severity", "")
                row[3].text = issue.get("description", "")
                row[4].text = issue.get("suggestion", "")

        # -- Supplementary Questions --
        if questions:
            doc.add_page_break()
            doc.add_heading("Supplementary Questions", level=1)
            for q in questions:
                p = doc.add_paragraph()
                p.add_run(f'[{q.get("req_id", "")}] ').bold = True
                p.add_run(q.get("question", ""))
                if q.get("target_defect"):
                    doc.add_paragraph(
                        f'  Addresses: {q["target_defect"]}',
                        style='List Bullet'
                    )
                status = q.get("status", "open")
                doc.add_paragraph(f'  Status: {status}')

    # -- Write to buffer --
    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    logger.info("Generated Word document (%d bytes)", buffer.getbuffer().nbytes)
    return buffer
