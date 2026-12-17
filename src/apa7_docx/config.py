"""Paper metadata and APA 7 style settings."""

from __future__ import annotations

from dataclasses import dataclass

from docx.document import Document as DocumentObject
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

# Fonts APA 7 lists as acceptable for student papers.
APA7_FONTS: tuple[str, ...] = (
    "Times New Roman",
    "Calibri",
    "Arial",
    "Georgia",
    "Lucida Sans Unicode",
)


@dataclass
class PaperMetadata:
    """Cover page details, usually read from YAML frontmatter."""

    title: str
    author: str
    institution: str
    course: str
    instructor: str
    date: str
    short_title: str | None = None


@dataclass
class StyleConfig:
    """Formatting options. Defaults follow APA 7 student paper format."""

    font_name: str = "Times New Roman"
    font_size: float = 12
    margin_inches: float = 1.0
    first_line_indent_inches: float = 0.5
    hanging_indent_inches: float = 0.5
    page_numbers: bool = True

    def __post_init__(self) -> None:
        if not isinstance(self.font_name, str) or not self.font_name.strip():
            raise ValueError("font_name must be a non-empty string")
        self.font_name = self.font_name.strip()
        self.font_size = float(self.font_size)
        if self.font_size <= 0:
            raise ValueError("font_size must be greater than 0")
        if self.margin_inches < 0 or self.first_line_indent_inches < 0 or self.hanging_indent_inches < 0:
            raise ValueError("margins and indents cannot be negative")

    def apply(self, doc: DocumentObject) -> None:
        """Apply margins, base font, double spacing, and optional header page numbers."""
        for section in doc.sections:
            for attr in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
                setattr(section, attr, Inches(self.margin_inches))

        normal = doc.styles["Normal"]
        normal.font.name = self.font_name
        normal.font.size = Pt(self.font_size)
        rpr = normal.element.get_or_add_rPr()
        rfonts = rpr.find(qn("w:rFonts"))
        if rfonts is None:
            rfonts = OxmlElement("w:rFonts")
            rpr.append(rfonts)
        for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
            if qn(attr) in rfonts.attrib:
                del rfonts.attrib[qn(attr)]
        for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
            rfonts.set(qn(attr), self.font_name)

        pf = normal.paragraph_format
        pf.line_spacing_rule = WD_LINE_SPACING.DOUBLE
        pf.space_after = Pt(0)
        pf.space_before = Pt(0)

        for section in doc.sections:
            header = section.header
            header.is_linked_to_previous = False
            paragraph = header.paragraphs[0]
            for child in list(paragraph._p):
                if child.tag != qn("w:pPr"):
                    paragraph._p.remove(child)
            if self.page_numbers:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                _add_page_field(paragraph)


def _add_page_field(paragraph) -> None:
    """Insert a Word PAGE field so the header shows the current page number."""
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    cached = OxmlElement("w:t")
    cached.text = "1"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    for element in (begin, instr, separate, cached, end):
        run._r.append(element)
