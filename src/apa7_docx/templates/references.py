"""References page: page break, centered heading, hanging indents, hyperlinks."""

from __future__ import annotations

from docx.document import Document as DocumentObject
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches

from ..config import StyleConfig
from ..parser import Run
from .runs import add_runs


def render(doc: DocumentObject, references: list[list[Run]], style: StyleConfig) -> None:
    if not references:
        return
    heading = doc.add_paragraph()
    heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
    heading.paragraph_format.page_break_before = True
    heading.add_run("References").bold = True

    for entry in references:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(style.hanging_indent_inches)
        p.paragraph_format.first_line_indent = Inches(-style.hanging_indent_inches)
        add_runs(p, entry)
