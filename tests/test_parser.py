"""Markdown and frontmatter parsing."""

from __future__ import annotations

from pathlib import Path

import pytest

from apa7_docx.parser import (
    FigureBlock,
    HeadingBlock,
    ParagraphBlock,
    parse_file,
    parse_inlines,
    parse_markdown,
)
from apa7_docx.titlecase import to_title_case


def test_frontmatter_blocks_figures_and_references(paper: Path) -> None:
    parsed = parse_file(paper / "assignment.md")

    assert parsed.metadata.title == "Data Modeling for USDA Child Nutrition"
    assert parsed.metadata.author == "Andrew Tamburino"
    assert parsed.metadata.institution == "Southern New Hampshire University"
    assert parsed.metadata.course == "CS-590 Database Design & Development"
    assert parsed.metadata.instructor == "Ron Miller"
    assert parsed.metadata.date == "December 2026"
    assert parsed.style.font_name is None
    assert parsed.style.font_size_pt is None
    assert parsed.style.page_numbers is None

    paragraph = parsed.blocks[0]
    assert isinstance(paragraph, ParagraphBlock)
    assert any(run.italic and run.text == "relational" for run in paragraph.runs)
    assert any(run.bold and run.text == "data integrity" for run in paragraph.runs)

    headings = [block for block in parsed.blocks if isinstance(block, HeadingBlock)]
    assert [(block.level, block.text) for block in headings] == [
        (1, "comparison of data modeling techniques"),
        (2, "scalability and accuracy"),
        (1, "entity-relationship diagram"),
    ]

    figures = [block for block in parsed.blocks if isinstance(block, FigureBlock)]
    assert figures[0].title == "USDA child nutrition database entity-relationship diagram"
    assert figures[0].image_path == (paper / "erd.png").resolve()
    assert figures[0].note_runs is not None
    assert any("primary key" in run.text for run in figures[0].note_runs)
    assert figures[1].title == "second diagram"
    assert figures[1].note_runs is None
    assert not any(
        isinstance(block, HeadingBlock) and block.text.lower() == "references"
        for block in parsed.blocks
    )

    assert len(parsed.references) == 2
    first, second = parsed.references
    assert any(
        run.italic and run.text == "How to draw entity relationship diagrams (ERDs)"
        for run in first.runs
    )
    assert any(
        run.url == "https://www.gliffy.com/blog/how-to-draw-an-entity-relationship-diagram"
        for run in first.runs
    )
    assert any(run.italic and run.text == "What is data modeling?" for run in second.runs)
    assert any(
        run.url == "https://www.ibm.com/think/topics/data-modeling" for run in second.runs
    )
    assert second.runs[-1].text.endswith(".")


def test_style_frontmatter_and_yaml_date(tmp_path: Path) -> None:
    text = """---
title: Quoted Title
author: A. Person
font: calibri
font_size: 11
page_numbers: false
date: 2026-12-17
---

Hello.
"""
    parsed = parse_markdown(text, base_dir=tmp_path)
    assert parsed.metadata.title == "Quoted Title"
    assert parsed.metadata.date == "December 17, 2026"
    assert parsed.style.font_name == "Calibri"
    assert parsed.style.font_size_pt == 11
    assert parsed.style.page_numbers is False


def test_yaml_date_drops_zero_padding(tmp_path: Path) -> None:
    parsed = parse_markdown("---\ntitle: T\ndate: 2026-03-07\n---\n\nHi.\n", base_dir=tmp_path)
    assert parsed.metadata.date == "March 7, 2026"


def test_inline_marks_urls_and_escapes() -> None:
    runs = parse_inlines(r"See *italic* and **bold** and ***both*** at https://example.com/path.")
    assert [(run.text, run.bold, run.italic, run.url) for run in runs] == [
        ("See ", False, False, None),
        ("italic", False, True, None),
        (" and ", False, False, None),
        ("bold", True, False, None),
        (" and ", False, False, None),
        ("both", True, True, None),
        (" at ", False, False, None),
        ("https://example.com/path", False, False, "https://example.com/path"),
        (".", False, False, None),
    ]
    assert parse_inlines(r"a \*literal\* star")[0].text == "a *literal* star"


def test_hash_levels_and_reference_layouts(tmp_path: Path) -> None:
    single_line = """---
title: T
---

# Level one
#### Still a subheading

## References
First. *Work*. https://example.com/a
Second. *Other*. https://example.com/b
"""
    parsed = parse_markdown(single_line, base_dir=tmp_path)
    headings = [block for block in parsed.blocks if isinstance(block, HeadingBlock)]
    assert [block.level for block in headings] == [1, 2]
    assert len(parsed.references) == 2

    wrapped = """---
title: T
---

## References

Author. (2024).
*Wrapped title*.
https://example.com/wrap

Other. (2024). *Next*. https://example.com/next
"""
    parsed = parse_markdown(wrapped, base_dir=tmp_path)
    assert len(parsed.references) == 1 + 1
    joined = "".join(run.text for run in parsed.references[0].runs)
    assert "Author. (2024)." in joined
    assert any(run.italic and run.text == "Wrapped title" for run in parsed.references[0].runs)
    assert any(run.url == "https://example.com/wrap" for run in parsed.references[0].runs)


def test_parser_errors(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="frontmatter"):
        parse_markdown("No frontmatter\n", base_dir=tmp_path)
    with pytest.raises(ValueError, match="closing"):
        parse_markdown("---\ntitle: T\n\nHello\n", base_dir=tmp_path)
    with pytest.raises(ValueError, match="Unsupported font"):
        parse_markdown("---\ntitle: T\nfont: Comic Sans MS\n---\n\nHi\n", base_dir=tmp_path)
    with pytest.raises(ValueError, match="missing a title"):
        parse_markdown("---\ntitle: T\n---\n\n![](x.png)\n", base_dir=tmp_path)
    with pytest.raises(ValueError, match="local files"):
        parse_markdown(
            "---\ntitle: T\n---\n\n![Chart](https://example.com/a.png)\n",
            base_dir=tmp_path,
        )


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("comparison of data modeling techniques", "Comparison of Data Modeling Techniques"),
        ("scalability and accuracy", "Scalability and Accuracy"),
        (
            "USDA child nutrition database entity-relationship diagram",
            "USDA Child Nutrition Database Entity-Relationship Diagram",
        ),
        ("a note on the model", "A Note on the Model"),
        ("models: a closer look", "Models: A Closer Look"),
        ("ERDs for USDA", "ERDs for USDA"),
        ("state-of-the-art methods", "State-of-the-Art Methods"),
    ],
)
def test_title_case(source: str, expected: str) -> None:
    assert to_title_case(source) == expected


