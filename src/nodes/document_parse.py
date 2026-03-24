"""Parse PDF and DOCX requirement documents.

Supports:
- PDF files via PyMuPDF (fitz) with full text extraction
- DOCX files via python-docx with paragraph and table extraction
- Plain text files as fallback
"""

import os
import logging

import fitz  # PyMuPDF

from src.state import RequirementsState

logger = logging.getLogger(__name__)


def parse_pptx(path: str) -> str:
    """Extract text from a PPTX file.

    Extracts text from text frames, tables, and slide notes.

    Args:
        path: Path to the PPTX file.

    Returns:
        Extracted text organized by slide.
    """
    from pptx import Presentation

    prs = Presentation(path)
    slides = []

    for slide_num, slide in enumerate(prs.slides, 1):
        parts = []

        # Text frames (titles, body text, etc.)
        for shape in slide.shapes:
            if shape.has_text_frame:
                for paragraph in shape.text_frame.paragraphs:
                    text = paragraph.text.strip()
                    if text:
                        parts.append(text)

            # Tables
            if shape.has_table:
                table = shape.table
                for row in table.rows:
                    cells = [cell.text.strip() for cell in row.cells]
                    parts.append(" | ".join(cells))

        # Slide notes
        if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
            notes = slide.notes_slide.notes_text_frame.text.strip()
            if notes:
                parts.append(f"[Notes] {notes}")

        if parts:
            slides.append(f"[Slide {slide_num}]\n" + "\n".join(parts))

    logger.info("Extracted %d slides from PPTX: %s", len(slides), path)
    return "\n\n---SLIDE BREAK---\n\n".join(slides)


def parse_pdf(path: str) -> str:
    """Extract text from a PDF file.

    Args:
        path: Path to the PDF file.

    Returns:
        Extracted text with page breaks indicated.
    """
    doc = fitz.open(path)
    pages = []
    for page_num, page in enumerate(doc, 1):
        text = page.get_text("text").strip()
        if text:
            pages.append(f"[Page {page_num}]\n{text}")
    doc.close()

    logger.info("Extracted %d pages from PDF: %s", len(pages), path)
    return "\n\n---PAGE BREAK---\n\n".join(pages)


def parse_docx(path: str) -> str:
    """Extract text from a DOCX file, including tables.

    Args:
        path: Path to the DOCX file.

    Returns:
        Extracted text with paragraphs and table rows.
    """
    from docx import Document

    doc = Document(path)
    sections = []

    # Extract paragraphs
    for para in doc.paragraphs:
        text = para.text.strip()
        if text:
            sections.append(text)

    # Extract tables
    for table_idx, table in enumerate(doc.tables, 1):
        table_rows = []
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells]
            table_rows.append(" | ".join(cells))
        if table_rows:
            sections.append(f"\n[Table {table_idx}]")
            sections.extend(table_rows)

    logger.info(
        "Extracted %d sections from DOCX: %s", len(sections), path
    )
    return "\n\n".join(sections)


async def document_parse(state: RequirementsState) -> dict:
    """Parse a document file and extract its text content.

    Args:
        state: Current graph state with document_path set.

    Returns:
        Dict with raw_text containing the extracted document text.

    Raises:
        FileNotFoundError: If the document file does not exist.
        ValueError: If the file extension is not supported.
    """
    doc_path = state["document_path"]

    if not os.path.exists(doc_path):
        raise FileNotFoundError(f"Document file not found: {doc_path}")

    ext = os.path.splitext(doc_path)[1].lower()

    if ext == ".pdf":
        text = parse_pdf(doc_path)
    elif ext == ".pptx":
        text = parse_pptx(doc_path)
    elif ext in (".docx", ".doc"):
        text = parse_docx(doc_path)
    elif ext in (".txt", ".md"):
        with open(doc_path, "r", encoding="utf-8") as f:
            text = f.read()
        logger.info("Read plain text file: %s", doc_path)
    else:
        raise ValueError(
            f"Unsupported document format: '{ext}'. Supported: .pdf, .pptx, .docx, .doc, .txt, .md"
        )

    return {"raw_text": text}
