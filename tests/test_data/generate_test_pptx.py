#!/usr/bin/env python3
"""Generate a sample PPTX file for testing requirements parsing."""

from pathlib import Path

from pptx import Presentation
from pptx.util import Inches, Pt


def create_test_pptx():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    # --- Slide 1: Title + Text Boxes ---
    slide1 = prs.slides.add_slide(prs.slide_layouts[1])  # Title + Content
    slide1.shapes.title.text = "Student Portal - Requirements Overview"
    body = slide1.placeholders[1]
    tf = body.text_frame
    tf.text = "Project Goals"
    for req in [
        "REQ-001: The system shall allow students to register using university email.",
        "REQ-002: Students can view and update their personal profile information.",
        "REQ-003: The system shall support dark mode and light mode themes.",
        "REQ-004: Password reset via email link, expiring in 30 minutes.",
    ]:
        p = tf.add_paragraph()
        p.text = req
        p.level = 1
        p.font.size = Pt(14)

    # Add slide notes
    slide1.notes_slide.notes_text_frame.text = (
        "Note: REQ-003 is a nice-to-have for v2. "
        "Prioritize REQ-001 and REQ-002 for MVP launch."
    )

    # --- Slide 2: Table with requirements ---
    slide2 = prs.slides.add_slide(prs.slide_layouts[5])  # Blank
    slide2.shapes.title.text = "Functional Requirements Matrix" if slide2.shapes.title else None

    # Add title manually if blank layout
    txBox = slide2.shapes.add_textbox(Inches(0.5), Inches(0.3), Inches(10), Inches(0.8))
    txBox.text_frame.paragraphs[0].text = "Functional Requirements Matrix"
    txBox.text_frame.paragraphs[0].font.size = Pt(28)
    txBox.text_frame.paragraphs[0].font.bold = True

    rows, cols = 5, 4
    table = slide2.shapes.add_table(rows, cols, Inches(0.5), Inches(1.5), Inches(12), Inches(4)).table

    # Header
    headers = ["Req ID", "Description", "Priority", "Status"]
    for i, h in enumerate(headers):
        table.cell(0, i).text = h

    # Data
    data = [
        ("REQ-005", "Course search with full-text search and filters", "High", "Approved"),
        ("REQ-006", "Real-time enrollment conflict detection", "High", "Approved"),
        ("REQ-007", "Waitlist management with FIFO queue", "Medium", "Draft"),
        ("REQ-008", "Export academic transcript to PDF", "Medium", "In Review"),
    ]
    for r, row_data in enumerate(data, start=1):
        for c, val in enumerate(row_data):
            table.cell(r, c).text = val

    slide2.notes_slide.notes_text_frame.text = (
        "REQ-007 waitlist capacity should be configurable per course. "
        "Default: 20 students."
    )

    # --- Slide 3: Mixed content (bullet points + additional notes) ---
    slide3 = prs.slides.add_slide(prs.slide_layouts[1])
    slide3.shapes.title.text = "Non-Functional Requirements"
    body3 = slide3.placeholders[1]
    tf3 = body3.text_frame
    tf3.text = "Performance & Security"
    nfrs = [
        "NFR-001: API response time P95 < 500ms under 5000 concurrent users.",
        "NFR-002: All data in transit encrypted with TLS 1.3.",
        "NFR-003: System uptime SLA of 99.9% (max 8.76 hours downtime/year).",
        "NFR-004: Database backups every 6 hours with 30-day retention.",
        "NFR-005: The system should be reasonably secure against common attacks.",
    ]
    for nfr in nfrs:
        p = tf3.add_paragraph()
        p.text = nfr
        p.level = 1
        p.font.size = Pt(14)

    slide3.notes_slide.notes_text_frame.text = (
        "NFR-005 is intentionally vague - needs clarification. "
        "Should reference OWASP Top 10 at minimum."
    )

    # Save
    output_path = Path(__file__).parent / "sample_requirements.pptx"
    prs.save(str(output_path))
    print(f"Generated: {output_path}")


if __name__ == "__main__":
    create_test_pptx()
