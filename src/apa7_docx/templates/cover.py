"""APA 7 student title page."""

from __future__ import annotations

from docx.document import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.shared import Inches

from apa7_docx.config import PaperMetadata, ResolvedStyle
from apa7_docx.templates.common import add_text

# The seed paper placed four double-spaced blank paragraphs before the title
# so the title block sits in the upper half of the page.
_LEADING_BLANK_PARAGRAPHS = 4


def add_cover(document: Document, metadata: PaperMetadata, ctx: ResolvedStyle) -> None:
    """Centered bold title, author, institution, course, instructor, date, then a page break."""
    _leading_space(document)
    for text, bold in _lines(metadata):
        paragraph = document.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.first_line_indent = Inches(0)
        add_text(paragraph, text, ctx, bold=bold)

    break_paragraph = document.add_paragraph()
    break_paragraph.paragraph_format.first_line_indent = Inches(0)
    break_paragraph.add_run().add_break(WD_BREAK.PAGE)


def _leading_space(document: Document) -> None:
    paragraphs = document.paragraphs
    if len(paragraphs) == 1 and not paragraphs[0].text:
        _clear_indent(paragraphs[0])
        remaining = _LEADING_BLANK_PARAGRAPHS - 1
    else:
        remaining = _LEADING_BLANK_PARAGRAPHS
    for _ in range(remaining):
        _clear_indent(document.add_paragraph())


def _clear_indent(paragraph) -> None:
    paragraph.paragraph_format.first_line_indent = Inches(0)


def _lines(metadata: PaperMetadata) -> list[tuple[str, bool]]:
    rows = [
        (metadata.title, True),
        (metadata.author, False),
        (metadata.institution, False),
        (metadata.course, False),
        (metadata.instructor, False),
        (metadata.date, False),
    ]
    return [(text, bold) for text, bold in rows if text]
