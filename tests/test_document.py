"""Generated APA 7 document formatting."""

from __future__ import annotations

from pathlib import Path

import pytest
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

from apa7_docx import APA_FONTS, PaperMetadata, StyleConfig, generate
from apa7_docx.config import APA_RECOMMENDED_SIZE_PT


def _page_break_indexes(document: Document) -> list[int]:
    found = []
    for index, paragraph in enumerate(document.paragraphs):
        if paragraph.paragraph_format.page_break_before:
            found.append(index)
            continue
        for br in paragraph._p.findall(".//" + qn("w:br")):
            if br.get(qn("w:type")) == "page":
                found.append(index)
                break
    return found


def _image_width(paragraph) -> int:
    extent = paragraph._p.find(".//" + qn("wp:extent"))
    assert extent is not None
    return int(extent.get("cx"))


def test_default_paper_matches_apa_student_layout(paper: Path, tmp_path: Path) -> None:
    destination = generate(paper / "assignment.md", tmp_path / "nested" / "paper.docx")
    document = Document(destination)

    normal = document.styles["Normal"]
    assert normal.font.name == "Times New Roman"
    assert normal.font.size == Pt(12)
    assert normal.paragraph_format.line_spacing_rule == WD_LINE_SPACING.DOUBLE
    assert normal.paragraph_format.space_before == Pt(0)
    assert normal.paragraph_format.space_after == Pt(0)
    r_fonts = normal.element.rPr.rFonts
    assert r_fonts.get(qn("w:ascii")) == "Times New Roman"
    assert r_fonts.get(qn("w:eastAsia")) == "Times New Roman"

    section = document.sections[0]
    for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        assert getattr(section, side) == Inches(1)
    assert section.different_first_page_header_footer is False
    header = section.header.paragraphs[0]
    assert header.alignment == WD_ALIGN_PARAGRAPH.RIGHT
    assert "PAGE" in section.header._element.xml

    paragraphs = document.paragraphs
    assert all(not paragraph.text for paragraph in paragraphs[:4])
    assert [paragraph.text for paragraph in paragraphs[4:10]] == [
        "Data Modeling for USDA Child Nutrition",
        "Andrew Tamburino",
        "Southern New Hampshire University",
        "CS-590 Database Design & Development",
        "Ron Miller",
        "December 2026",
    ]
    assert paragraphs[4].alignment == WD_ALIGN_PARAGRAPH.CENTER
    assert paragraphs[4].runs[0].bold is True
    assert all(paragraph.alignment == WD_ALIGN_PARAGRAPH.CENTER for paragraph in paragraphs[5:10])
    assert paragraphs[5].runs[0].bold is False

    breaks = _page_break_indexes(document)
    assert breaks[0] == 10
    assert paragraphs[10].text == ""
    assert paragraphs[11].text == "Data Modeling for USDA Child Nutrition"
    assert paragraphs[11].alignment == WD_ALIGN_PARAGRAPH.CENTER
    assert paragraphs[11].runs[0].bold is True

    body = next(paragraph for paragraph in paragraphs if "relational" in paragraph.text)
    assert body.paragraph_format.first_line_indent == Inches(0.5)
    assert any(run.italic and run.text == "relational" for run in body.runs)
    assert any(run.bold and run.text == "data integrity" for run in body.runs)

    level_1 = next(
        paragraph
        for paragraph in paragraphs
        if paragraph.text == "Comparison of Data Modeling Techniques"
    )
    assert level_1.alignment == WD_ALIGN_PARAGRAPH.CENTER
    assert level_1.runs[0].bold is True
    assert not level_1.runs[0].italic
    assert level_1.paragraph_format.keep_with_next is True

    level_2 = next(
        paragraph for paragraph in paragraphs if paragraph.text == "Scalability and Accuracy"
    )
    assert level_2.alignment == WD_ALIGN_PARAGRAPH.LEFT
    assert level_2.runs[0].bold is True
    assert level_2.paragraph_format.keep_with_next is True

    figure = next(paragraph for paragraph in paragraphs if paragraph.text == "Figure 1")
    index = paragraphs.index(figure)
    assert figure.runs[0].bold is True
    assert figure.alignment == WD_ALIGN_PARAGRAPH.LEFT
    assert figure.paragraph_format.keep_with_next is True
    title = paragraphs[index + 1]
    assert title.runs[0].italic is True
    assert title.text == "USDA Child Nutrition Database Entity-Relationship Diagram"
    image = paragraphs[index + 2]
    assert image.alignment == WD_ALIGN_PARAGRAPH.CENTER
    assert image.paragraph_format.line_spacing_rule == WD_LINE_SPACING.SINGLE
    assert _image_width(image) == int(Inches(8 / 72))
    note = paragraphs[index + 3]
    assert note.runs[0].italic is True
    assert note.runs[0].text.startswith("Note.")
    assert "primary key" in note.text
    assert note.paragraph_format.first_line_indent == Inches(0)

    figure_2 = next(paragraph for paragraph in paragraphs if paragraph.text == "Figure 2")
    index = paragraphs.index(figure_2)
    assert paragraphs[index + 1].text == "Second Diagram"
    assert paragraphs[index + 1].runs[0].italic is True
    assert _image_width(paragraphs[index + 2]) == int(Inches(6.5))
    assert paragraphs[index + 3].text == "References"

    references = paragraphs[index + 3]
    assert references.alignment == WD_ALIGN_PARAGRAPH.CENTER
    assert references.runs[0].bold is True
    assert references.paragraph_format.page_break_before is True
    assert references.paragraph_format.keep_with_next is True

    first_entry = paragraphs[index + 4]
    second_entry = paragraphs[index + 5]
    for entry in (first_entry, second_entry):
        assert entry.paragraph_format.left_indent == Inches(0.5)
        assert entry.paragraph_format.first_line_indent == Inches(-0.5)
    assert any(
        run.italic and "How to draw entity relationship diagrams" in run.text
        for run in first_entry.runs
    )
    assert any(run.italic and run.text == "What is data modeling?" for run in second_entry.runs)
    link = second_entry._p.find(qn("w:hyperlink"))
    assert link is not None
    relation = second_entry.part.rels[link.get(qn("r:id"))]
    assert relation.is_external
    assert relation.target_ref == "https://www.ibm.com/think/topics/data-modeling"
    assert second_entry.text.endswith(".")


@pytest.mark.parametrize("font", APA_FONTS)
def test_every_apa_font_can_be_selected(paper: Path, tmp_path: Path, font: str) -> None:
    destination = generate(paper / "assignment.md", tmp_path / "paper.docx", font=font)
    document = Document(destination)
    assert document.styles["Normal"].font.name == font
    assert document.styles["Normal"].element.rPr.rFonts.get(qn("w:eastAsia")) == font
    assert font in APA_RECOMMENDED_SIZE_PT


def test_frontmatter_calibri_and_explicit_overrides(paper: Path, tmp_path: Path) -> None:
    source = paper / "assignment.md"
    text = source.read_text(encoding="utf-8").replace(
        "date: December 2026\n",
        "date: December 2026\nfont: Calibri\nfont_size: 11\npage_numbers: false\n",
    )
    source.write_text(text, encoding="utf-8")

    from_frontmatter = generate(source, tmp_path / "frontmatter.docx")
    document = Document(from_frontmatter)
    assert document.styles["Normal"].font.name == "Calibri"
    assert document.styles["Normal"].font.size == Pt(11)
    assert "PAGE" not in document.sections[0].header._element.xml

    styled = generate(
        source,
        tmp_path / "style.docx",
        style=StyleConfig(font_name="Arial", page_numbers=True),
    )
    styled_doc = Document(styled)
    assert styled_doc.styles["Normal"].font.name == "Arial"
    assert styled_doc.styles["Normal"].font.size == Pt(11)
    assert "PAGE" in styled_doc.sections[0].header._element.xml

    forced = generate(source, tmp_path / "forced.docx", font="Georgia", font_size=12)
    forced_doc = Document(forced)
    assert forced_doc.styles["Normal"].font.name == "Georgia"
    assert forced_doc.styles["Normal"].font.size == Pt(12)


def test_metadata_override_and_errors(paper: Path, tmp_path: Path) -> None:
    destination = generate(
        paper / "assignment.md",
        tmp_path / "paper.docx",
        metadata=PaperMetadata(author="Someone Else"),
    )
    document = Document(destination)
    assert document.paragraphs[5].text == "Someone Else"
    assert document.paragraphs[4].text == "Data Modeling for USDA Child Nutrition"

    missing_image = tmp_path / "missing.md"
    missing_image.write_text(
        "---\ntitle: T\n---\n\n![Gone](no-such.png)\n",
        encoding="utf-8",
    )
    with pytest.raises(FileNotFoundError, match="Figure image not found"):
        generate(missing_image, tmp_path / "missing.docx")

    missing_title = tmp_path / "untitled.md"
    missing_title.write_text("---\nauthor: A\n---\n\nHello.\n", encoding="utf-8")
    with pytest.raises(ValueError, match="title"):
        generate(missing_title, tmp_path / "untitled.docx")

    with pytest.raises(ValueError, match="Unsupported font"):
        generate(paper / "assignment.md", tmp_path / "bad.docx", font="Comic Sans MS")
