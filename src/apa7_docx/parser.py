"""Parse assignment Markdown (YAML frontmatter or the cs590 title-block layout)."""

from __future__ import annotations

import datetime as _dt
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .config import PaperMetadata

REQUIRED_FIELDS = ("title", "author", "institution", "course", "instructor", "date")

_IMAGE_RE = re.compile(r'^!\[(?P<alt>[^\]]*)\]\(\s*<?(?P<src>[^)>\s]+)>?(?:\s+"[^"]*")?\s*\)$')
_HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
_FIGURE_LABEL_RE = re.compile(r"^\**\s*Figure\s+\d+\s*\**$", re.IGNORECASE)
_NOTE_RE = re.compile(r"^\s*(?:\*Note\.\*|\*Note\*\.|Note\.)\s*(?P<text>.*)$")
_URL_RE = re.compile(r"https?://[^\s<>]+")
_ITALIC_LINE_RE = re.compile(r"^\*(?!\*)(.+?)\*$|^_(?!_)(.+?)_$")


@dataclass
class Run:
    text: str
    bold: bool = False
    italic: bool = False
    url: str | None = None


@dataclass
class Paragraph:
    runs: list[Run]


@dataclass
class Heading:
    text: str
    level: int  # 1 = APA Level 1 (centered), 2 = APA Level 2 (left)


@dataclass
class Figure:
    number: int
    title: str
    path: Path
    note: list[Run] | None = None


Block = Paragraph | Heading | Figure


@dataclass
class ParsedPaper:
    metadata: PaperMetadata
    blocks: list[Block]
    references: list[list[Run]]
    font_override: str | None = None
    font_size_override: float | None = None
    source_dir: Path = field(default_factory=Path)


class ParseError(ValueError):
    """Raised when the Markdown file cannot be turned into a paper."""


# ---------------------------------------------------------------- inline runs

def _split_urls(text: str, bold: bool, italic: bool, link_urls: bool) -> list[Run]:
    if not link_urls or "http" not in text:
        return [Run(text, bold, italic)] if text else []
    runs: list[Run] = []
    pos = 0
    for m in _URL_RE.finditer(text):
        url = m.group(0)
        # Keep sentence punctuation that follows a URL outside the link.
        trailing = ""
        while url and url[-1] in ".,;:":
            trailing = url[-1] + trailing
            url = url[:-1]
        while url.endswith(")") and url.count("(") < url.count(")"):
            trailing = ")" + trailing
            url = url[:-1]
        if m.start() > pos:
            runs.append(Run(text[pos:m.start()], bold, italic))
        runs.append(Run(url, bold, italic, url=url))
        if trailing:
            runs.append(Run(trailing, bold, italic))
        pos = m.end()
    if pos < len(text):
        runs.append(Run(text[pos:], bold, italic))
    return runs


def _emphasis(text: str, bold: bool, italic: bool, link_urls: bool) -> list[Run]:
    runs: list[Run] = []
    pattern = re.compile(r"\*\*(.+?)\*\*|\*(?!\s)(.+?)(?<!\s)\*")
    pos = 0
    for m in pattern.finditer(text):
        if m.start() > pos:
            runs.extend(_split_urls(text[pos:m.start()], bold, italic, link_urls))
        if m.group(1) is not None:
            runs.extend(_emphasis(m.group(1), True, italic, link_urls))
        else:
            runs.extend(_emphasis(m.group(2), bold, True, link_urls))
        pos = m.end()
    if pos < len(text):
        runs.extend(_split_urls(text[pos:], bold, italic, link_urls))
    return [r for r in runs if r.text]


def parse_inline(text: str, link_urls: bool = False) -> list[Run]:
    """Split text into runs, honoring **bold** and *italic*. Optionally detect URLs."""
    return _emphasis(text.strip(), False, False, link_urls)


def runs_text(runs: list[Run]) -> str:
    return "".join(r.text for r in runs)


# ---------------------------------------------------------------- frontmatter

def _stringify(value) -> str:
    if isinstance(value, (_dt.date, _dt.datetime)):
        return f"{value.strftime('%B')} {value.day}, {value.year}"
    return str(value).strip()


def _metadata_from_mapping(data: dict) -> PaperMetadata:
    missing = [f for f in REQUIRED_FIELDS if data.get(f) in (None, "")]
    if missing:
        raise ParseError("Frontmatter is missing: " + ", ".join(missing))
    short = data.get("short_title")
    return PaperMetadata(
        **{f: _stringify(data[f]) for f in REQUIRED_FIELDS},
        short_title=_stringify(short) if short else None,
    )


def _split_frontmatter(lines: list[str]) -> tuple[dict | None, list[str]]:
    start = 0
    while start < len(lines) and not lines[start].strip():
        start += 1
    if start >= len(lines) or lines[start].strip() != "---":
        return None, lines
    for end in range(start + 1, len(lines)):
        if lines[end].strip() in ("---", "..."):
            data = yaml.safe_load("\n".join(lines[start + 1:end])) or {}
            if not isinstance(data, dict):
                raise ParseError("YAML frontmatter must be a mapping of keys to values")
            return data, lines[end + 1:]
    raise ParseError("YAML frontmatter starts with '---' but is never closed")


def _legacy_title_block(lines: list[str]) -> tuple[PaperMetadata | None, list[str]]:
    """Handle the cs590 assignment.md layout:

    # Title / author / institution / course / instructor / date / --- / # Title / body
    """
    idx = [i for i, line in enumerate(lines) if line.strip() == "---"]
    if not idx:
        return None, lines
    sep = idx[0]
    head = [line.strip() for line in lines[:sep] if line.strip()]
    if len(head) < 6 or not head[0].startswith("# "):
        return None, lines
    values = [head[0][2:].strip()] + [h.rstrip() for h in head[1:6]]
    meta = PaperMetadata(*values)
    return meta, lines[sep + 1:]


# ---------------------------------------------------------------- blocks

def _is_references_heading(line: str) -> bool:
    m = _HEADING_RE.match(line.strip())
    return bool(m and m.group(2).strip().lower() == "references")


def _paragraphs(lines: list[str]) -> list[str]:
    """Group lines into blank-line separated paragraphs, joined with spaces."""
    out: list[str] = []
    current: list[str] = []
    for line in lines:
        if line.strip():
            current.append(line.strip())
        elif current:
            out.append(" ".join(current))
            current = []
    if current:
        out.append(" ".join(current))
    return out


def _next_content(paras: list[str], i: int) -> str | None:
    return paras[i] if i < len(paras) else None


def _parse_body(paras: list[str], base_dir: Path, title: str) -> tuple[list[Block], int]:
    blocks: list[Block] = []
    fig_count = 0
    i = 0
    # Drop a repeated "# Title" line at the top of the body.
    if paras and (m := _HEADING_RE.match(paras[0])) and len(m.group(1)) == 1:
        if m.group(2).strip().lower() == title.strip().lower() or len(paras) > 1:
            i = 1
    while i < len(paras):
        text = paras[i]
        image = _IMAGE_RE.match(text)
        if image:
            fig_count += 1
            src = Path(image.group("src"))
            path = src if src.is_absolute() else (base_dir / src)
            note = None
            nxt = _next_content(paras, i + 1)
            if nxt and (nm := _NOTE_RE.match(nxt)):
                note = parse_inline(nm.group("text"))
                i += 1
            blocks.append(Figure(fig_count, image.group("alt").strip(), path, note))
            i += 1
            continue
        if _FIGURE_LABEL_RE.match(text):
            # "**Figure 1**" label written above the image; the figure block adds its own.
            i += 1
            continue
        italic_line = _ITALIC_LINE_RE.match(text)
        if italic_line:
            caption = (italic_line.group(1) or italic_line.group(2) or "").strip()
            nxt = _next_content(paras, i + 1)
            if nxt and (im := _IMAGE_RE.match(nxt)) and im.group("alt").strip() == caption:
                i += 1
                continue
        heading = _HEADING_RE.match(text)
        if heading:
            hashes = len(heading.group(1))
            level = 1 if hashes <= 2 else 2
            blocks.append(Heading(runs_text(parse_inline(heading.group(2))), level))
            i += 1
            continue
        blocks.append(Paragraph(parse_inline(text)))
        i += 1
    return blocks, fig_count


def _parse_references(lines: list[str]) -> list[list[Run]]:
    entries: list[str] = []
    non_empty = [line for line in lines if line.strip()]
    has_blank_separators = any(not line.strip() for line in lines[1:-1]) if len(lines) > 2 else False
    groups = _paragraphs(lines) if has_blank_separators else [l.strip() for l in non_empty]
    for g in groups:
        g = re.sub(r"^(?:[-*+]\s+|\d+\.\s+)", "", g)
        if g:
            entries.append(g)
    return [parse_inline(e, link_urls=True) for e in entries]


def parse_markdown(source: str | Path) -> ParsedPaper:
    path = Path(source)
    text = path.read_text(encoding="utf-8-sig")
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")

    font_override = None
    font_size_override = None
    data, rest = _split_frontmatter(lines)
    if data is not None:
        metadata = _metadata_from_mapping(data)
        if data.get("font"):
            font_override = str(data["font"]).strip()
        if data.get("font_size") not in (None, ""):
            font_size_override = float(data["font_size"])
    else:
        metadata, rest = _legacy_title_block(rest)
        if metadata is None:
            raise ParseError(
                f"{path} has no YAML frontmatter. Add a '---' block with "
                + ", ".join(REQUIRED_FIELDS)
                + "."
            )

    ref_start = next((i for i, line in enumerate(rest) if _is_references_heading(line)), None)
    if ref_start is None:
        body_lines, ref_lines = rest, []
    else:
        body_lines, ref_lines = rest[:ref_start], rest[ref_start + 1:]

    blocks, _ = _parse_body(_paragraphs(body_lines), path.parent, metadata.title)
    return ParsedPaper(
        metadata=metadata,
        blocks=blocks,
        references=_parse_references(ref_lines),
        font_override=font_override,
        font_size_override=font_size_override,
        source_dir=path.parent,
    )
