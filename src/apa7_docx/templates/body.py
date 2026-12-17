"""Body pages: repeated title, headings, paragraphs, and figures."""

from __future__ import annotations

from pathlib import Path

from docx.document import Document as DocumentObject
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.image.image import Image
from docx.shared import Inches

from ..config import PaperMetadata, StyleConfig
from ..parser import Block, Figure, Heading, Paragraph
from .runs import add_runs

MAX_IMAGE_WIDTH_INCHES = 6.5


def _paragraph(doc: DocumentObject, indent: float | None = None):
    p = doc.add_paragraph()
    if indent:
        p.paragraph_format.first_line_indent = Inches(indent)
    return p


def _render_heading(doc: DocumentObject, heading: Heading) -> None:
    p = _paragraph(doc)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER if heading.level == 1 else WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.keep_with_next = True
    p.add_run(heading.text).bold = True


def _render_figure(doc: DocumentObject, figure: Figure, style: StyleConfig) -> None:
    if not Path(figure.path).is_file():
        raise FileNotFoundError(f"Figure {figure.number} image not found: {figure.path}")

    label = _paragraph(doc)
    label.paragraph_format.keep_with_next = True
    label.add_run(f"Figure {figure.number}").bold = True

    if figure.title:
        caption = _paragraph(doc)
        caption.paragraph_format.keep_with_next = True
        caption.add_run(figure.title).italic = True

    image = _paragraph(doc)
    image.alignment = WD_ALIGN_PARAGRAPH.CENTER
    image.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    image.paragraph_format.keep_with_next = figure.note is not None
    max_width = min(MAX_IMAGE_WIDTH_INCHES, 8.5 - 2 * style.margin_inches)
    width = max_width
    try:
        info = Image.from_file(str(figure.path))
        native = info.px_width / (info.horz_dpi or 96)
        width = min(native, max_width)
    except Exception:
        pass
    image.add_run().add_picture(str(figure.path), width=Inches(width))

    if figure.note is not None:
        note = _paragraph(doc)
        note.add_run("Note. ").italic = True
        add_runs(note, figure.note)


def render(doc: DocumentObject, metadata: PaperMetadata, blocks: list[Block], style: StyleConfig) -> None:
    title = _paragraph(doc)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.add_run(metadata.title).bold = True

    for block in blocks:
        if isinstance(block, Heading):
            _render_heading(doc, block)
        elif isinstance(block, Figure):
            _render_figure(doc, block, style)
        elif isinstance(block, Paragraph):
            p = _paragraph(doc, style.first_line_indent_inches)
            add_runs(p, block.runs)
