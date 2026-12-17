"""Shared paragraph and run helpers."""

from __future__ import annotations

from docx.document import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Length, Pt
from docx.text.paragraph import Paragraph

from apa7_docx.config import ResolvedStyle
from apa7_docx.parser import InlineRun

_HYPERLINK_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink"


def add_paragraph(
    document: Document,
    *,
    align: WD_ALIGN_PARAGRAPH | None = None,
    first_line_indent: Length | None = None,
    left_indent: Length | None = None,
    keep_with_next: bool = False,
    page_break_before: bool = False,
    line_spacing: WD_LINE_SPACING | None = None,
) -> Paragraph:
    paragraph = document.add_paragraph()
    formatting = paragraph.paragraph_format
    if align is not None:
        paragraph.alignment = align
    if first_line_indent is not None:
        formatting.first_line_indent = first_line_indent
    if left_indent is not None:
        formatting.left_indent = left_indent
    if keep_with_next:
        formatting.keep_with_next = True
    if page_break_before:
        formatting.page_break_before = True
    if line_spacing is not None:
        formatting.line_spacing_rule = line_spacing
    return paragraph


def apply_font(run, ctx: ResolvedStyle) -> None:
    """Set the run typeface, including East Asian and complex-script slots."""
    run.font.name = ctx.font_name
    run.font.size = Pt(ctx.font_size_pt)
    r_pr = run._element.get_or_add_rPr()
    r_fonts = r_pr.find(qn("w:rFonts"))
    if r_fonts is None:
        r_fonts = OxmlElement("w:rFonts")
        r_pr.append(r_fonts)
    _set_rfonts(r_fonts, ctx.font_name)


def add_text(
    paragraph: Paragraph,
    text: str,
    ctx: ResolvedStyle,
    *,
    bold: bool = False,
    italic: bool = False,
):
    run = paragraph.add_run(text)
    run.bold = bold
    run.italic = italic
    apply_font(run, ctx)
    return run


def write_runs(paragraph: Paragraph, runs: list[InlineRun], ctx: ResolvedStyle) -> None:
    for run in runs:
        if run.url:
            add_hyperlink(
                paragraph,
                run.text,
                run.url,
                ctx,
                bold=run.bold,
                italic=run.italic,
            )
            continue
        add_text(paragraph, run.text, ctx, bold=run.bold, italic=run.italic)


def add_hyperlink(
    paragraph: Paragraph,
    text: str,
    url: str,
    ctx: ResolvedStyle,
    *,
    bold: bool = False,
    italic: bool = False,
) -> None:
    """Append a clickable external hyperlink run to ``paragraph``."""
    relation_id = paragraph.part.relate_to(url, _HYPERLINK_REL, is_external=True)
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), relation_id)

    run = OxmlElement("w:r")
    r_pr = OxmlElement("w:rPr")
    r_style = OxmlElement("w:rStyle")
    r_style.set(qn("w:val"), "Hyperlink")
    r_pr.append(r_style)

    r_fonts = OxmlElement("w:rFonts")
    _set_rfonts(r_fonts, ctx.font_name)
    r_pr.append(r_fonts)

    half_points = str(int(round(ctx.font_size_pt * 2)))
    for tag in ("w:sz", "w:szCs"):
        size = OxmlElement(tag)
        size.set(qn("w:val"), half_points)
        r_pr.append(size)
    if bold:
        r_pr.append(OxmlElement("w:b"))
        r_pr.append(OxmlElement("w:bCs"))
    if italic:
        r_pr.append(OxmlElement("w:i"))
        r_pr.append(OxmlElement("w:iCs"))

    color = OxmlElement("w:color")
    color.set(qn("w:val"), "0563C1")
    r_pr.append(color)
    underline = OxmlElement("w:u")
    underline.set(qn("w:val"), "single")
    r_pr.append(underline)
    run.append(r_pr)

    text_node = OxmlElement("w:t")
    if text[:1].isspace() or text[-1:].isspace():
        text_node.set(qn("xml:space"), "preserve")
    text_node.text = text
    run.append(text_node)
    hyperlink.append(run)
    paragraph._p.append(hyperlink)


def _set_rfonts(r_fonts, font_name: str) -> None:
    for local in ("ascii", "hAnsi", "cs", "eastAsia"):
        r_fonts.set(qn(f"w:{local}"), font_name)
    for local in ("asciiTheme", "hAnsiTheme", "cstheme", "eastAsiaTheme"):
        key = qn(f"w:{local}")
        if key in r_fonts.attrib:
            del r_fonts.attrib[key]
