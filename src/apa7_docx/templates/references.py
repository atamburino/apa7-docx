"""APA 7 reference list."""

from __future__ import annotations

from docx.document import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches

from apa7_docx.config import ResolvedStyle
from apa7_docx.parser import ReferenceEntry
from apa7_docx.templates.common import add_paragraph, add_text, write_runs


def add_references(
    document: Document,
    entries: list[ReferenceEntry],
    ctx: ResolvedStyle,
) -> None:
    """Start the reference list on its own page with a hanging indent."""
    heading = add_paragraph(
        document,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        first_line_indent=Inches(0),
        keep_with_next=True,
        page_break_before=True,
    )
    add_text(heading, "References", ctx, bold=True)

    for entry in entries:
        paragraph = add_paragraph(
            document,
            align=WD_ALIGN_PARAGRAPH.LEFT,
            left_indent=Inches(0.5),
            first_line_indent=Inches(-0.5),
        )
        write_runs(paragraph, entry.runs, ctx)
