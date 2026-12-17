import shutil
import struct
import subprocess
import sys
import zlib
from pathlib import Path

import pytest
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

from apa7_docx import PaperMetadata, StyleConfig, generate, parse_markdown
from apa7_docx.cli import main
from apa7_docx.parser import Figure, Heading, Paragraph, ParseError, runs_text

FRONTMATTER = """---
title: Data Modeling for USDA Child Nutrition
author: Andrew Tamburino
institution: Southern New Hampshire University
course: CS-590 Database Design & Development
instructor: Ron Miller
date: December 2026
---
"""

BODY = """
Opening paragraph with *emphasis* and **strong** words.

## Comparison of Data Modeling Techniques

Each model stores the data differently.

### Lookup Tables

A Level 2 section.

{figure}
## References

Gliffy. (2025, August 15). *How to draw entity relationship diagrams (ERDs)*. https://www.gliffy.com/blog/how-to-draw-an-entity-relationship-diagram

IBM. (2024, December 17). *What is data modeling?* https://www.ibm.com/think/topics/data-modeling

MongoDB. (n.d.). *Data modeling in MongoDB*. MongoDB Docs. Retrieved December 11, 2026, from https://www.mongodb.com/docs/manual/data-modeling/
"""


def png_bytes(width: int, height: int) -> bytes:
    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    raw = b"".join(b"\x00" + b"\x33\x66\x99" * width for _ in range(height))
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


@pytest.fixture
def paper(tmp_path: Path) -> Path:
    (tmp_path / "img").mkdir()
    (tmp_path / "img" / "erd.png").write_bytes(png_bytes(40, 20))
    figure = (
        "![USDA Child Nutrition Database Entity-Relationship Diagram](img/erd.png)\n\n"
        "*Note.* PK marks a primary key and FK marks a foreign key.\n\n"
    )
    md = tmp_path / "assignment.md"
    md.write_text(FRONTMATTER + BODY.format(figure=figure), encoding="utf-8")
    return md


def normal_font(doc: Document) -> str:
    return doc.styles["Normal"].element.rPr.rFonts.get(qn("w:ascii"))


def texts(doc: Document) -> list[str]:
    return [p.text for p in doc.paragraphs]


# ------------------------------------------------------------------ parsing

def test_frontmatter_parsing(paper: Path):
    parsed = parse_markdown(paper)
    assert parsed.metadata == PaperMetadata(
        title="Data Modeling for USDA Child Nutrition",
        author="Andrew Tamburino",
        institution="Southern New Hampshire University",
        course="CS-590 Database Design & Development",
        instructor="Ron Miller",
        date="December 2026",
    )
    headings = [(b.text, b.level) for b in parsed.blocks if isinstance(b, Heading)]
    assert headings == [("Comparison of Data Modeling Techniques", 1), ("Lookup Tables", 2)]
    first = parsed.blocks[0]
    assert isinstance(first, Paragraph)
    assert [(r.text, r.italic, r.bold) for r in first.runs if r.italic or r.bold] == [
        ("emphasis", True, False),
        ("strong", False, True),
    ]
    figures = [b for b in parsed.blocks if isinstance(b, Figure)]
    assert len(figures) == 1
    assert figures[0].number == 1
    assert figures[0].path == paper.parent / "img" / "erd.png"
    assert "".join(r.text for r in figures[0].note).startswith("PK marks")
    assert len(parsed.references) == 3
    assert parsed.font_override is None


def test_frontmatter_font_and_missing_fields(tmp_path: Path):
    md = tmp_path / "a.md"
    md.write_text(FRONTMATTER.replace("---\n", "---\nfont: Georgia\nfont_size: 11\n", 1) + "\nBody.\n")
    parsed = parse_markdown(md)
    assert parsed.font_override == "Georgia"
    assert parsed.font_size_override == 11

    bad = tmp_path / "bad.md"
    bad.write_text("---\ntitle: Only Title\n---\n\nBody.\n")
    with pytest.raises(ParseError, match="author"):
        parse_markdown(bad)


def test_legacy_cs590_title_block():
    legacy = Path("/workspace/cs590/m1/1-3-data-modeling/assignment.md")
    if not legacy.exists():
        pytest.skip("cs590 sample not on this machine")
    parsed = parse_markdown(legacy)
    assert parsed.metadata.title == "Data Modeling for USDA Child Nutrition"
    assert parsed.metadata.instructor == "Ron Miller"
    assert [b.number for b in parsed.blocks if isinstance(b, Figure)] == [1]
    assert not any(isinstance(b, Paragraph) and b.runs and runs_text(b.runs).strip() == "Figure 1" for b in parsed.blocks)
    assert len(parsed.references) == 3


# ------------------------------------------------------------------ styling

def test_default_times_new_roman(paper: Path):
    doc = Document(generate(paper))
    assert normal_font(doc) == "Times New Roman"
    rfonts = doc.styles["Normal"].element.rPr.rFonts
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        assert rfonts.get(qn(attr)) == "Times New Roman"
    normal = doc.styles["Normal"]
    assert normal.font.size == Pt(12)
    assert normal.paragraph_format.line_spacing_rule == WD_LINE_SPACING.DOUBLE
    section = doc.sections[0]
    assert section.left_margin == Inches(1) and section.top_margin == Inches(1)
    assert section.right_margin == Inches(1) and section.bottom_margin == Inches(1)


def test_calibri_override_and_frontmatter_font(paper: Path, tmp_path: Path):
    doc = Document(generate(paper, tmp_path / "calibri.docx", font="Calibri"))
    assert normal_font(doc) == "Calibri"

    doc = Document(generate(paper, tmp_path / "style.docx", StyleConfig(font_name="Arial")))
    assert normal_font(doc) == "Arial"

    paper.write_text(paper.read_text().replace("date: December 2026", "date: December 2026\nfont: Georgia"))
    doc = Document(generate(paper, tmp_path / "georgia.docx"))
    assert normal_font(doc) == "Georgia"
    doc = Document(generate(paper, tmp_path / "georgia-override.docx", font="Calibri"))
    assert normal_font(doc) == "Calibri"


def test_style_validation():
    with pytest.raises(ValueError):
        StyleConfig(font_name="  ")
    assert StyleConfig(font_name="Some Custom Font").font_name == "Some Custom Font"


def test_default_output_path(paper: Path):
    out = generate(paper)
    assert out == paper.with_suffix(".docx")
    assert out.exists()


# ------------------------------------------------------------------ cover

def test_cover_page(paper: Path):
    doc = Document(generate(paper))
    paras = doc.paragraphs
    assert [p.text for p in paras[:4]] == ["", "", "", ""]
    expected = [
        "Data Modeling for USDA Child Nutrition",
        "Andrew Tamburino",
        "Southern New Hampshire University",
        "CS-590 Database Design & Development",
        "Ron Miller",
        "December 2026",
    ]
    assert [p.text for p in paras[4:10]] == expected
    for p in paras[4:10]:
        assert p.alignment == WD_ALIGN_PARAGRAPH.CENTER
    assert paras[4].runs[0].bold is True
    assert not paras[5].runs[0].bold
    assert paras[10]._p.xpath('.//w:br[@w:type="page"]')
    # Body repeats the full title, bold and centered.
    assert paras[11].text == "Data Modeling for USDA Child Nutrition"
    assert paras[11].runs[0].bold is True
    assert paras[11].alignment == WD_ALIGN_PARAGRAPH.CENTER


# ------------------------------------------------------------------ body

def test_headings_and_body_paragraphs(paper: Path):
    doc = Document(generate(paper))
    by_text = {p.text: p for p in doc.paragraphs}
    level1 = by_text["Comparison of Data Modeling Techniques"]
    assert level1.alignment == WD_ALIGN_PARAGRAPH.CENTER
    assert level1.runs[0].bold is True
    assert level1.paragraph_format.keep_with_next is True

    level2 = by_text["Lookup Tables"]
    assert level2.alignment == WD_ALIGN_PARAGRAPH.LEFT
    assert level2.runs[0].bold is True
    assert level2.paragraph_format.keep_with_next is True

    body = by_text["Each model stores the data differently."]
    assert body.paragraph_format.first_line_indent == Inches(0.5)

    opening = next(p for p in doc.paragraphs if p.text.startswith("Opening paragraph"))
    assert [r.text for r in opening.runs if r.italic] == ["emphasis"]
    assert [r.text for r in opening.runs if r.bold] == ["strong"]


def test_figure(paper: Path, tmp_path: Path):
    doc = Document(generate(paper))
    paras = doc.paragraphs
    idx = texts(doc).index("Figure 1")
    label = paras[idx]
    assert label.runs[0].bold is True
    caption = paras[idx + 1]
    assert caption.text == "USDA Child Nutrition Database Entity-Relationship Diagram"
    assert caption.runs[0].italic is True
    image = paras[idx + 2]
    assert image.alignment == WD_ALIGN_PARAGRAPH.CENTER
    assert image.paragraph_format.line_spacing_rule == WD_LINE_SPACING.SINGLE
    assert len(doc.inline_shapes) == 1
    note = paras[idx + 3]
    assert note.text == "Note. PK marks a primary key and FK marks a foreign key."
    assert note.runs[0].text == "Note. " and note.runs[0].italic is True


def test_wide_figure_is_capped(paper: Path):
    (paper.parent / "img" / "erd.png").write_bytes(png_bytes(2000, 500))
    doc = Document(generate(paper))
    assert doc.inline_shapes[0].width <= Inches(6.5)


def test_missing_figure_raises(paper: Path):
    (paper.parent / "img" / "erd.png").unlink()
    with pytest.raises(FileNotFoundError):
        generate(paper)


# ------------------------------------------------------------------ references

def test_references(paper: Path):
    doc = Document(generate(paper))
    paras = doc.paragraphs
    idx = texts(doc).index("References")
    heading = paras[idx]
    assert heading.runs[0].bold is True
    assert heading.alignment == WD_ALIGN_PARAGRAPH.CENTER
    assert heading.paragraph_format.page_break_before is True

    refs = paras[idx + 1:]
    assert len(refs) == 3
    for p in refs:
        assert p.paragraph_format.left_indent == Inches(0.5)
        assert p.paragraph_format.first_line_indent == Inches(-0.5)
    assert [r.text for r in refs[0].runs if r.italic] == ["How to draw entity relationship diagrams (ERDs)"]
    assert refs[2].text.endswith("https://www.mongodb.com/docs/manual/data-modeling/")

    links = doc.element.body.xpath(".//w:hyperlink")
    assert len(links) == 3
    targets = {rel.target_ref for rel in doc.part.rels.values() if rel.reltype.endswith("/hyperlink")}
    assert targets == {
        "https://www.gliffy.com/blog/how-to-draw-an-entity-relationship-diagram",
        "https://www.ibm.com/think/topics/data-modeling",
        "https://www.mongodb.com/docs/manual/data-modeling/",
    }
    link_text = "".join(t.text for t in links[1].xpath(".//w:t"))
    assert link_text == "https://www.ibm.com/think/topics/data-modeling"


# ------------------------------------------------------------------ header

def test_header_page_numbers(paper: Path, tmp_path: Path):
    doc = Document(generate(paper))
    header = doc.sections[0].header.paragraphs[0]
    assert header.alignment == WD_ALIGN_PARAGRAPH.RIGHT
    instr = header._p.xpath(".//w:instrText")
    assert instr and "PAGE" in instr[0].text

    doc = Document(generate(paper, tmp_path / "nopages.docx", page_numbers=False))
    assert not doc.sections[0].header.paragraphs[0]._p.xpath(".//w:instrText")


# ------------------------------------------------------------------ CLI

def test_cli(paper: Path, tmp_path: Path):
    out = tmp_path / "cli.docx"
    assert main([str(paper), "-o", str(out), "--font", "Calibri"]) == 0
    assert normal_font(Document(out)) == "Calibri"

    assert main([str(paper), "--no-page-numbers"]) == 0
    doc = Document(paper.with_suffix(".docx"))
    assert normal_font(doc) == "Times New Roman"
    assert not doc.sections[0].header.paragraphs[0]._p.xpath(".//w:instrText")


def test_cli_console_script(paper: Path, tmp_path: Path):
    exe = shutil.which("apa7-docx", path=str(Path(sys.executable).parent))
    if exe is None:
        pytest.skip("console script not installed")
    out = tmp_path / "script.docx"
    result = subprocess.run([str(exe), str(paper), "-o", str(out), "--font-size", "11"], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert Document(out).styles["Normal"].font.size == Pt(11)


def test_cli_missing_input(tmp_path: Path):
    assert main([str(tmp_path / "nope.md")]) == 2
