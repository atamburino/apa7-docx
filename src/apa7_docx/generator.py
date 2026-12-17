"""Build an APA 7 ``.docx`` from an assignment Markdown file."""

from __future__ import annotations

from pathlib import Path

from docx import Document

from apa7_docx.config import (
    DEFAULT_FONT,
    DEFAULT_FONT_SIZE_PT,
    PaperMetadata,
    ResolvedStyle,
    StyleConfig,
)
from apa7_docx.parser import ParsedDocument, parse_file
from apa7_docx.templates.body import add_body
from apa7_docx.templates.cover import add_cover
from apa7_docx.templates.document import configure_document
from apa7_docx.templates.references import add_references


def generate(
    source: str | Path,
    output: str | Path,
    *,
    metadata: PaperMetadata | None = None,
    style: StyleConfig | None = None,
    font: str | None = None,
    font_size: float | None = None,
    page_numbers: bool | None = None,
) -> Path:
    """Build an APA 7 student paper at ``output`` from the Markdown file ``source``.

    Style precedence, highest first:

    1. ``font``, ``font_size``, and ``page_numbers``
    2. fields set on ``style``
    3. YAML frontmatter (``font``, ``font_size``, ``page_numbers``)
    4. Times New Roman, 12 pt, page numbers on

    Metadata fields set on ``metadata`` override the same frontmatter keys.
    """
    parsed = parse_file(source)
    resolved_metadata = _merge_metadata(metadata, parsed.metadata)
    if not (resolved_metadata.title or "").strip():
        raise ValueError(
            "A paper title is required. Set YAML frontmatter `title` or pass PaperMetadata."
        )
    ctx = _resolve_style(parsed, style, font, font_size, page_numbers)

    document = Document()
    configure_document(document, ctx)
    add_cover(document, resolved_metadata, ctx)
    add_body(document, resolved_metadata, parsed.blocks, ctx)
    if parsed.references:
        add_references(document, parsed.references, ctx)

    destination = Path(output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    document.save(str(destination))
    return destination


def _merge_metadata(explicit: PaperMetadata | None, parsed: PaperMetadata) -> PaperMetadata:
    override = explicit or PaperMetadata()

    def pick(chosen: str | None, fallback: str | None) -> str | None:
        return fallback if chosen is None else chosen

    return PaperMetadata(
        title=pick(override.title, parsed.title),
        author=pick(override.author, parsed.author),
        institution=pick(override.institution, parsed.institution),
        course=pick(override.course, parsed.course),
        instructor=pick(override.instructor, parsed.instructor),
        date=pick(override.date, parsed.date),
    )


def _resolve_style(
    parsed: ParsedDocument,
    style: StyleConfig | None,
    font: str | None,
    font_size: float | None,
    page_numbers: bool | None,
) -> ResolvedStyle:
    chosen = style or StyleConfig()
    checked = StyleConfig(
        font_name=_first(font, chosen.font_name, parsed.style.font_name, DEFAULT_FONT),
        font_size_pt=_first(
            font_size,
            chosen.font_size_pt,
            parsed.style.font_size_pt,
            DEFAULT_FONT_SIZE_PT,
        ),
        page_numbers=bool(
            _first(page_numbers, chosen.page_numbers, parsed.style.page_numbers, True)
        ),
    )
    assert checked.font_name is not None
    assert checked.font_size_pt is not None
    assert checked.page_numbers is not None
    return ResolvedStyle(
        font_name=checked.font_name,
        font_size_pt=checked.font_size_pt,
        page_numbers=checked.page_numbers,
    )


def _first(*values):
    for value in values:
        if value is not None:
            return value
    return None
