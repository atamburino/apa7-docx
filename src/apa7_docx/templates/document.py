"""Page setup shared by every APA 7 student paper: margins, Normal, header."""

from __future__ import annotations

from docx.document import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

from apa7_docx.config import ResolvedStyle
from apa7_docx.templates.common import _set_rfonts, apply_font


def configure_document(document: Document, ctx: ResolvedStyle) -> None:
    """Apply 1-inch margins, double-spaced Normal, and the page-number header."""
    _margins(document)
    _normal_style(document, ctx)
    _document_defaults(document, ctx)
    _header(document, ctx)
    _update_fields_on_open(document)


def _margins(document: Document) -> None:
    section = document.sections[0]
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.header_distance = Inches(0.5)
    section.footer_distance = Inches(0.5)
    section.different_first_page_header_footer = False


def _normal_style(document: Document, ctx: ResolvedStyle) -> None:
    normal = document.styles["Normal"]
    normal.font.name = ctx.font_name
    normal.font.size = Pt(ctx.font_size_pt)
    r_pr = normal.element.get_or_add_rPr()
    r_fonts = r_pr.find(qn("w:rFonts"))
    if r_fonts is None:
        r_fonts = OxmlElement("w:rFonts")
        r_pr.append(r_fonts)
    _set_rfonts(r_fonts, ctx.font_name)

    formatting = normal.paragraph_format
    formatting.line_spacing_rule = WD_LINE_SPACING.DOUBLE
    formatting.space_before = Pt(0)
    formatting.space_after = Pt(0)


def _document_defaults(document: Document, ctx: ResolvedStyle) -> None:
    styles = document.styles.element
    defaults = styles.find(qn("w:docDefaults"))
    if defaults is None:
        defaults = OxmlElement("w:docDefaults")
        styles.insert(0, defaults)

    r_pr_default = _child(defaults, "w:rPrDefault")
    r_pr = _child(r_pr_default, "w:rPr")
    r_fonts = r_pr.find(qn("w:rFonts"))
    if r_fonts is None:
        r_fonts = OxmlElement("w:rFonts")
        r_pr.append(r_fonts)
    _set_rfonts(r_fonts, ctx.font_name)
    half_points = str(int(round(ctx.font_size_pt * 2)))
    for tag in ("w:sz", "w:szCs"):
        node = r_pr.find(qn(tag))
        if node is None:
            node = OxmlElement(tag)
            r_pr.append(node)
        node.set(qn("w:val"), half_points)

    p_pr_default = _child(defaults, "w:pPrDefault")
    p_pr = _child(p_pr_default, "w:pPr")
    spacing = p_pr.find(qn("w:spacing"))
    if spacing is None:
        spacing = OxmlElement("w:spacing")
        p_pr.append(spacing)
    spacing.set(qn("w:before"), "0")
    spacing.set(qn("w:after"), "0")
    # 240 twips is single spacing; 480 is double.
    spacing.set(qn("w:line"), "480")
    spacing.set(qn("w:lineRule"), "auto")


def _header(document: Document, ctx: ResolvedStyle) -> None:
    header = document.sections[0].header
    header.is_linked_to_previous = False
    paragraph = header.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    formatting = paragraph.paragraph_format
    formatting.line_spacing_rule = WD_LINE_SPACING.SINGLE
    formatting.space_before = Pt(0)
    formatting.space_after = Pt(0)
    formatting.first_line_indent = Inches(0)
    for child in list(paragraph._p):
        if child.tag == qn("w:r"):
            paragraph._p.remove(child)
    if ctx.page_numbers:
        _page_field(paragraph, ctx)


def _page_field(paragraph, ctx: ResolvedStyle) -> None:
    """Insert a PAGE field. Word refreshes the displayed number when the file opens."""

    def field_run():
        run = paragraph.add_run()
        apply_font(run, ctx)
        return run._r

    begin_run = field_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    begin_run.append(begin)

    instruction_run = field_run()
    instruction = OxmlElement("w:instrText")
    instruction.set(qn("xml:space"), "preserve")
    instruction.text = " PAGE "
    instruction_run.append(instruction)

    separate_run = field_run()
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    separate_run.append(separate)

    placeholder = paragraph.add_run("1")
    apply_font(placeholder, ctx)

    end_run = field_run()
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    end_run.append(end)


def _update_fields_on_open(document: Document) -> None:
    settings = document.settings.element
    node = settings.find(qn("w:updateFields"))
    if node is None:
        node = OxmlElement("w:updateFields")
        settings.append(node)
    node.set(qn("w:val"), "true")


def _child(parent, tag: str):
    found = parent.find(qn(tag))
    if found is None:
        found = OxmlElement(tag)
        parent.append(found)
    return found
