"""Build an APA 7 .docx from an assignment Markdown file."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from docx import Document

from .config import StyleConfig
from .parser import parse_markdown
from .templates import render_body, render_cover, render_references


def generate(
    source: str | Path,
    output: str | Path | None = None,
    style: StyleConfig | None = None,
    *,
    font: str | None = None,
    font_size: float | None = None,
    page_numbers: bool | None = None,
) -> Path:
    """Convert ``source`` Markdown to a .docx and return the output path.

    Font precedence: explicit ``font``/``font_size`` arguments, then values on a
    passed ``style``, then ``font``/``font_size`` in the frontmatter, then the
    Times New Roman 12 pt defaults. If ``output`` is omitted, the .docx is
    written next to the source with the same stem.
    """
    source = Path(source)
    out_path = Path(output) if output is not None else source.with_suffix(".docx")
    paper = parse_markdown(source)

    if style is None:
        cfg = StyleConfig()
        if paper.font_override:
            cfg.font_name = paper.font_override
        if paper.font_size_override:
            cfg.font_size = paper.font_size_override
    else:
        cfg = replace(style)
    if font is not None:
        cfg.font_name = font
    if font_size is not None:
        cfg.font_size = font_size
    if page_numbers is not None:
        cfg.page_numbers = page_numbers
    cfg.__post_init__()

    doc = Document()
    cfg.apply(doc)
    render_cover(doc, paper.metadata)
    render_body(doc, paper.metadata, paper.blocks, cfg)
    render_references(doc, paper.references, cfg)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(out_path)
    return out_path
