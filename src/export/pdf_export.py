"""Generate PDF documents from analysis results using fpdf2."""

import io
import logging
from datetime import datetime
from pathlib import Path

from fpdf import FPDF

logger = logging.getLogger(__name__)

LANGUAGE_LABELS = {
    "en": "English",
    "zh": "中文 (Chinese)",
    "ms": "Bahasa Melayu (Malay)",
}

# Font directory
_FONT_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "fonts"


class SRSReport(FPDF):
    """Custom FPDF subclass for SRS reports."""

    def __init__(self, language: str = "en", *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._language = language
        self._has_unicode_font = False

        # Try to register Noto Sans SC for Unicode support
        regular = _FONT_DIR / "NotoSansSC-Regular.ttf"
        bold = _FONT_DIR / "NotoSansSC-Bold.ttf"
        if regular.exists():
            self.add_font("NotoSans", "", str(regular))
            self.add_font("NotoSans", "I", str(regular))
            if bold.exists():
                self.add_font("NotoSans", "B", str(bold))
                self.add_font("NotoSans", "BI", str(bold))
            else:
                self.add_font("NotoSans", "B", str(regular))
                self.add_font("NotoSans", "BI", str(regular))
            self._has_unicode_font = True

    def _set_font(self, style: str = "", size: int = 10):
        """Set font, using NotoSans for Unicode support if available."""
        if self._has_unicode_font:
            self.set_font("NotoSans", style, size)
        else:
            self.set_font("Helvetica", style, size)

    def header(self):
        self._set_font("I", 8)
        self.cell(0, 10, "Software Requirements Specification", align="C")
        self.ln(10)

    def footer(self):
        self.set_y(-15)
        self._set_font("I", 8)
        self.cell(0, 10, f"Page {self.page_no()}/{{nb}}", align="C")

    def chapter_title(self, title, level=1):
        sizes = {1: 16, 2: 14, 3: 12}
        self._set_font("B", sizes.get(level, 12))
        self.multi_cell(0, 10, title, new_x="LMARGIN", new_y="NEXT")
        self.ln(4)

    def body_text(self, text):
        self._set_font("", 10)
        self.multi_cell(0, 6, text or "")
        self.ln(2)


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


def _render_markdown_to_pdf(pdf: SRSReport, markdown_text: str):
    """Markdown-to-PDF renderer for translated content."""
    import re
    for line in markdown_text.split("\n"):
        stripped = line.strip()
        if not stripped:
            pdf.ln(3)
            continue
        # Table separator lines — skip
        if re.match(r'^\|[\s\-:|]+\|$', stripped):
            continue
        # Horizontal rule
        if re.match(r'^-{3,}$', stripped) or re.match(r'^\*{3,}$', stripped):
            pdf.ln(3)
            continue
        if stripped.startswith("#### "):
            pdf._set_font("B", 11)
            pdf.multi_cell(0, 7, _strip_inline_md(stripped[5:]), new_x="LMARGIN", new_y="NEXT")
            pdf.ln(2)
        elif stripped.startswith("### "):
            pdf.chapter_title(_strip_inline_md(stripped[4:]), level=3)
        elif stripped.startswith("## "):
            pdf.chapter_title(_strip_inline_md(stripped[3:]), level=2)
        elif stripped.startswith("# "):
            pdf.chapter_title(_strip_inline_md(stripped[2:]), level=1)
        elif stripped.startswith("- ") or stripped.startswith("* "):
            pdf._set_font("", 10)
            old_l = pdf.l_margin
            pdf.set_left_margin(old_l + 5)
            pdf.set_x(old_l + 5)
            pdf.multi_cell(0, 6, f"• {_strip_inline_md(stripped[2:])}", new_x="LMARGIN", new_y="NEXT")
            pdf.set_left_margin(old_l)
        elif re.match(r'^\d+\.\s', stripped):
            # Numbered list
            pdf._set_font("", 10)
            old_l = pdf.l_margin
            pdf.set_left_margin(old_l + 5)
            pdf.set_x(old_l + 5)
            pdf.multi_cell(0, 6, _strip_inline_md(stripped), new_x="LMARGIN", new_y="NEXT")
            pdf.set_left_margin(old_l)
        elif stripped.startswith("> "):
            # Blockquote
            pdf._set_font("I", 10)
            old_l = pdf.l_margin
            pdf.set_left_margin(old_l + 10)
            pdf.set_x(old_l + 10)
            pdf.multi_cell(0, 6, _strip_inline_md(stripped[2:]), new_x="LMARGIN", new_y="NEXT")
            pdf.set_left_margin(old_l)
        elif stripped.startswith("|") and stripped.endswith("|"):
            # Table data row — render columns separated by spaces
            cols = [_strip_inline_md(c.strip()) for c in stripped.strip("|").split("|")]
            pdf._set_font("", 10)
            pdf.multi_cell(0, 6, "    ".join(cols), new_x="LMARGIN", new_y="NEXT")
        else:
            pdf.body_text(_strip_inline_md(stripped))


def generate_pdf_report(session_data: dict, report_type: str = "full", language: str = "en") -> io.BytesIO:
    """Generate a PDF document from session data.

    Args:
        session_data: Full session data dict.
        report_type: "full" or "summary".
        language: Output language code ("en", "zh", "ms").

    Returns:
        BytesIO buffer containing the PDF file.
    """
    pdf = SRSReport(language=language)
    pdf.alias_nb_pages()
    pdf.set_auto_page_break(auto=True, margin=15)

    requirements = session_data.get("requirements", [])
    quality_report = session_data.get("quality_report", {})
    quality_score = session_data.get("quality_score", 0)
    questions = session_data.get("supplementary_questions", [])
    lang_label = LANGUAGE_LABELS.get(language, language)

    # -- Cover Page --
    pdf.add_page()
    pdf.ln(40)
    pdf._set_font("B", 24)
    pdf.cell(0, 15, "Software Requirements", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 15, "Specification", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(20)
    pdf._set_font("", 14)
    pdf.cell(0, 10, f"Quality Score: {round(quality_score * 100)}%", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 10, f"Total Requirements: {len(requirements)}", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 10, f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 10, f"Language: {lang_label}", align="C", new_x="LMARGIN", new_y="NEXT")

    # For non-English languages, use the translated report if available
    if language != "en":
        translated = session_data.get("report_translated", "")
        if translated:
            pdf.add_page()
            _render_markdown_to_pdf(pdf, translated)
            buffer = io.BytesIO()
            pdf.output(buffer)
            buffer.seek(0)
            logger.info("Generated PDF document (translated, %d bytes)", buffer.getbuffer().nbytes)
            return buffer

    # -- Requirements --
    pdf.add_page()
    pdf.chapter_title("Requirements", level=1)

    categories = {}
    for req in requirements:
        cat = req.get("category", "Uncategorized") or "Uncategorized"
        categories.setdefault(cat, []).append(req)

    for cat_name, cat_reqs in categories.items():
        pdf.chapter_title(cat_name.replace("_", " ").title(), level=2)

        for req in cat_reqs:
            # Req header
            pdf._set_font("B", 11)
            pdf.multi_cell(0, 7, f'{req.get("req_id", "")} - {req.get("title", "")}',
                           new_x="LMARGIN", new_y="NEXT")

            # Metadata
            pdf._set_font("I", 9)
            meta_parts = []
            if req.get("type"):
                meta_parts.append(f'Type: {req["type"]}')
            if req.get("priority"):
                meta_parts.append(f'Priority: {req["priority"]}')
            if meta_parts:
                pdf.cell(0, 5, " | ".join(meta_parts), new_x="LMARGIN", new_y="NEXT")

            # Description
            if req.get("description"):
                pdf.body_text(req["description"])

            # Acceptance Criteria
            criteria = req.get("acceptance_criteria", [])
            if criteria:
                pdf._set_font("B", 10)
                pdf.cell(0, 6, "Acceptance Criteria:", new_x="LMARGIN", new_y="NEXT")
                pdf._set_font("", 9)
                old_l = pdf.l_margin
                for c in criteria:
                    pdf.set_left_margin(old_l + 5)
                    pdf.set_x(old_l + 5)
                    pdf.multi_cell(0, 5, f"- {c}", new_x="LMARGIN", new_y="NEXT")
                pdf.set_left_margin(old_l)

            pdf.ln(4)

    if report_type == "full":
        # -- Quality Report --
        pdf.add_page()
        pdf.chapter_title("Quality Report", level=1)

        pdf._set_font("", 10)
        pdf.body_text(f'Total Requirements: {quality_report.get("total_requirements", len(requirements))}')
        pdf.body_text(f'Total Issues: {quality_report.get("total_issues", 0)}')
        pdf.body_text(f'Errors: {quality_report.get("errors", 0)}')
        pdf.body_text(f'Warnings: {quality_report.get("warnings", 0)}')
        pdf.body_text(f'Quality Score: {round(quality_score * 100)}%')

        # Issues
        all_issues = quality_report.get("all_issues", [])
        if all_issues:
            pdf.chapter_title("Issue Details", level=2)
            for issue in all_issues:
                pdf._set_font("B", 9)
                pdf.multi_cell(0, 5,
                               f'[{issue.get("severity", "").upper()}] {issue.get("req_id", "")} - {issue.get("issue_type", "")}',
                               new_x="LMARGIN", new_y="NEXT")
                pdf._set_font("", 9)
                pdf.body_text(issue.get("description", ""))
                if issue.get("suggestion"):
                    pdf._set_font("I", 9)
                    pdf.body_text(f'Suggestion: {issue["suggestion"]}')

        # Questions
        if questions:
            pdf.add_page()
            pdf.chapter_title("Supplementary Questions", level=1)
            for q in questions:
                pdf._set_font("B", 10)
                pdf.multi_cell(0, 6, f'[{q.get("req_id", "")}]', new_x="LMARGIN", new_y="NEXT")
                pdf._set_font("", 10)
                pdf.body_text(q.get("question", ""))
                if q.get("target_defect"):
                    pdf._set_font("I", 9)
                    pdf.body_text(f'Addresses: {q["target_defect"]}')

    # -- Write to buffer --
    buffer = io.BytesIO()
    pdf.output(buffer)
    buffer.seek(0)
    logger.info("Generated PDF document (%d bytes)", buffer.getbuffer().nbytes)
    return buffer
