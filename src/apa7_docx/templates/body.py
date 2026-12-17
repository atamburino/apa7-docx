"""Page 2 title, headings, body paragraphs, and figures."""

from __future__ import annotations

from pathlib import Path

from docx.document import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.image.image import Image as DocxImage
from docx.shared import Inches, Length

from apa7_docx.config import PaperMetadata, ResolvedStyle
from apa7_docx.parser import Block, FigureBlock, HeadingBlock, ParagraphBlock
from apa7_docx.templates.common import add_paragraph, add_text, write_runs
from apa7_docx.titlecase import to_title_case

_MAX_FIGURE_WIDTH = Inches(6.5)


def add_body(
    document: Document,
    metadata: PaperMetadata,
    blocks: list[Block],
    ctx: ResolvedStyle,
) -> None:
    """Repeat the bold centered title, then render body blocks in order."""
    title = add_paragraph(
        document,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        first_line_indent=Inches(0),
    )
    add_text(title, metadata.title or "", ctx, bold=True)

    figure_number = 0
    for block in blocks:
        if isinstance(block, HeadingBlock):
            if block.text.strip():
                _heading(document, block, ctx)
        elif isinstance(block, ParagraphBlock):
            _paragraph(document, block, ctx)
        elif isinstance(block, FigureBlock):
            figure_number += 1
            _figure(document, block, figure_number, ctx)


def _heading(document: Document, block: HeadingBlock, ctx: ResolvedStyle) -> None:
    # Level 1 is centered. Level 2 is flush left. Both are bold title case.
    align = WD_ALIGN_PARAGRAPH.CENTER if block.level == 1 else WD_ALIGN_PARAGRAPH.LEFT
    paragraph = add_paragraph(
        document,
        align=align,
        first_line_indent=Inches(0),
        keep_with_next=True,
    )
    add_text(paragraph, to_title_case(block.text), ctx, bold=True)


def _paragraph(document: Document, block: ParagraphBlock, ctx: ResolvedStyle) -> None:
    paragraph = add_paragraph(
        document,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        first_line_indent=Inches(0.5),
    )
    write_runs(paragraph, block.runs, ctx)


def _figure(document: Document, block: FigureBlock, number: int, ctx: ResolvedStyle) -> None:
    if not block.image_path.is_file():
        raise FileNotFoundError(f"Figure image not found: {block.image_path}")

    label = add_paragraph(
        document,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        first_line_indent=Inches(0),
        keep_with_next=True,
    )
    add_text(label, f"Figure {number}", ctx, bold=True)

    title = add_paragraph(
        document,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        first_line_indent=Inches(0),
        keep_with_next=True,
    )
    add_text(title, to_title_case(block.title), ctx, italic=True)

    picture = add_paragraph(
        document,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        first_line_indent=Inches(0),
        keep_with_next=block.note_runs is not None,
        line_spacing=WD_LINE_SPACING.SINGLE,
    )
    run = picture.add_run()
    run.add_picture(str(block.image_path), width=_figure_width(block.image_path))

    if block.note_runs is None:
        return
    note = add_paragraph(
        document,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        first_line_indent=Inches(0),
    )
    label_text = "Note. " if block.note_runs else "Note."
    add_text(note, label_text, ctx, italic=True)
    write_runs(note, block.note_runs, ctx)


def _figure_width(path: Path) -> Length:
    """Scale the image down to the 6.5-inch text width and do not scale it up."""
    image = DocxImage.from_file(str(path))
    if image.width > _MAX_FIGURE_WIDTH:
        return _MAX_FIGURE_WIDTH
    return image.width
