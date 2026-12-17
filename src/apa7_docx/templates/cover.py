"""APA 7 student title page."""

from __future__ import annotations

from docx.document import Document as DocumentObject
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.shared import Inches

from ..config import PaperMetadata

COVER_TOP_BLANK_LINES = 4


def render(doc: DocumentObject, metadata: PaperMetadata) -> None:
    center = WD_ALIGN_PARAGRAPH.CENTER
    for _ in range(COVER_TOP_BLANK_LINES):
        doc.add_paragraph()

    lines = [
        (metadata.title, True),
        (metadata.author, False),
        (metadata.institution, False),
        (metadata.course, False),
        (metadata.instructor, False),
        (metadata.date, False),
    ]
    for text, bold in lines:
        p = doc.add_paragraph()
        p.alignment = center
        r = p.add_run(text)
        r.bold = bold

    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
