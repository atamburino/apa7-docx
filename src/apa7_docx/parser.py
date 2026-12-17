"""Parse assignment Markdown into APA 7 blocks."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

import yaml

from apa7_docx.config import PaperMetadata, StyleConfig

_FRONTMATTER = re.compile(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*\r?\n?(.*)\Z", re.DOTALL)
_REFERENCES = re.compile(r"(?im)^#{1,6}[ \t]+references[ \t]*$")
_HEADING = re.compile(r"^(#{1,6})[ \t]+(.+?)\s*$")
_IMAGE = re.compile(
    r"^!\[([^\]]*)\]\(\s*(<[^>]+>|[^)\s]+)(?:\s+(?:\"[^\"]*\"|'[^']*'))?\s*\)\s*$"
)
_NOTE = re.compile(r"^(?:\*\*Note\.\*\*|\*Note\.\*|Note\.)\s*(.*)$", re.IGNORECASE)
_TRAILING_HASHES = re.compile(r"\s+#+\s*$")


@dataclass(frozen=True)
class InlineRun:
    """A span of text with optional bold, italic, and hyperlink target."""

    text: str
    bold: bool = False
    italic: bool = False
    url: str | None = None


@dataclass
class ParagraphBlock:
    """A body paragraph."""

    runs: list[InlineRun]


@dataclass
class HeadingBlock:
    """An APA heading. Level 1 comes from ``#``/``##``; level 2 from ``###`` and deeper."""

    level: int
    text: str


@dataclass
class FigureBlock:
    """A Markdown image, plus an optional note paragraph that follows it."""

    title: str
    image_path: Path
    note_runs: list[InlineRun] | None = None


@dataclass
class ReferenceEntry:
    """One reference-list entry."""

    runs: list[InlineRun]


Block = ParagraphBlock | HeadingBlock | FigureBlock


@dataclass
class ParsedDocument:
    """A parsed assignment: title-page fields, style hints, body, and references."""

    metadata: PaperMetadata
    style: StyleConfig
    blocks: list[Block] = field(default_factory=list)
    references: list[ReferenceEntry] = field(default_factory=list)


def parse_file(path: str | Path) -> ParsedDocument:
    """Parse the Markdown file at ``path``. Image paths are relative to its directory."""
    source = Path(path)
    text = source.read_text(encoding="utf-8-sig")
    return parse_markdown(text, base_dir=source.parent.resolve())


def parse_markdown(text: str, *, base_dir: Path) -> ParsedDocument:
    """Parse Markdown text with YAML frontmatter into structured blocks."""
    data, body = _split_frontmatter(text)
    if not isinstance(data, dict):
        raise ValueError("YAML frontmatter must be a mapping of keys to values.")
    prose, references = _split_references(body)
    return ParsedDocument(
        metadata=_metadata(data),
        style=_style(data),
        blocks=_blocks(prose, base_dir),
        references=_references(references),
    )


def parse_inlines(text: str) -> list[InlineRun]:
    """Split ``text`` into bold (``**``), italic (``*``), and ``http(s)`` runs."""
    runs: list[InlineRun] = []
    buffer: list[str] = []
    index = 0
    length = len(text)

    def flush() -> None:
        if buffer:
            runs.append(InlineRun("".join(buffer)))
            buffer.clear()

    while index < length:
        if text.startswith("***", index):
            end = text.find("***", index + 3)
            if end != -1:
                flush()
                runs.append(InlineRun(text[index + 3 : end], bold=True, italic=True))
                index = end + 3
                continue
        if text.startswith("**", index):
            end = text.find("**", index + 2)
            if end != -1:
                flush()
                runs.append(InlineRun(text[index + 2 : end], bold=True))
                index = end + 2
                continue
        if text.startswith("*", index):
            end = text.find("*", index + 1)
            if end != -1:
                flush()
                runs.append(InlineRun(text[index + 1 : end], italic=True))
                index = end + 1
                continue
        if text.startswith("https://", index) or text.startswith("http://", index):
            end = index
            while end < length and not text[end].isspace():
                end += 1
            raw = text[index:end]
            url, trailing = _split_url(raw)
            flush()
            if url:
                runs.append(InlineRun(url, url=url))
            if trailing:
                buffer.append(trailing)
            index = end
            continue
        if text[index] == "\\" and index + 1 < length:
            buffer.append(text[index + 1])
            index += 2
            continue
        buffer.append(text[index])
        index += 1
    flush()
    return [run for run in runs if run.text]


def _split_url(raw: str) -> tuple[str, str]:
    url = raw
    trailing = ""
    while url and url[-1] in ".,;:":
        trailing = url[-1] + trailing
        url = url[:-1]
    while url.endswith(")") and url.count("(") < url.count(")"):
        trailing = ")" + trailing
        url = url[:-1]
    return url, trailing


def _split_frontmatter(text: str) -> tuple[object, str]:
    stripped = text.lstrip("\ufeff")
    if not stripped.startswith("---"):
        raise ValueError(
            "Assignment Markdown must start with YAML frontmatter delimited by ---."
        )
    match = _FRONTMATTER.match(stripped)
    if match is None:
        raise ValueError("YAML frontmatter is missing its closing --- line.")
    loaded = yaml.safe_load(match.group(1))
    return ({} if loaded is None else loaded), match.group(2)


def _split_references(body: str) -> tuple[str, str]:
    match = _REFERENCES.search(body)
    if match is None:
        return body, ""
    return body[: match.start()], body[match.end() :]


def _metadata(data: dict[str, object]) -> PaperMetadata:
    def field_value(key: str) -> str | None:
        if key not in data or data[key] is None:
            return None
        return _stringify(data[key])

    return PaperMetadata(
        title=field_value("title"),
        author=field_value("author"),
        institution=field_value("institution"),
        course=field_value("course"),
        instructor=field_value("instructor"),
        date=field_value("date"),
    )


def _style(data: dict[str, object]) -> StyleConfig:
    font = data.get("font") if "font" in data else None
    if "font_size" in data:
        font_size = data.get("font_size")
    elif "font-size" in data:
        font_size = data.get("font-size")
    else:
        font_size = None
    if "page_numbers" in data:
        page_numbers = _optional_bool(data.get("page_numbers"))
    else:
        page_numbers = None
    return StyleConfig(
        font_name=None if font is None else str(font),
        font_size_pt=None if font_size is None else font_size,  # type: ignore[arg-type]
        page_numbers=page_numbers,
    )


def _optional_bool(value: object) -> bool | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in {"true", "yes", "1", "on"}:
            return True
        if lowered in {"false", "no", "0", "off"}:
            return False
    raise ValueError(f"page_numbers must be true or false, got {value!r}.")


def _stringify(value: object) -> str:
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, datetime):
        return _format_date(value.date())
    if isinstance(value, date):
        return _format_date(value)
    return str(value).strip()


def _format_date(value: date) -> str:
    return value.strftime("%B %d, %Y").replace(" 0", " ")


def _blocks(body: str, base_dir: Path) -> list[Block]:
    lines = body.splitlines()
    blocks: list[Block] = []
    buffer: list[str] = []
    index = 0

    def flush() -> None:
        text = " ".join(part.strip() for part in buffer).strip()
        buffer.clear()
        if text:
            blocks.append(ParagraphBlock(runs=parse_inlines(text)))

    while index < len(lines):
        line = lines[index].strip()
        if not line:
            flush()
            index += 1
            continue
        if line in {"---", "***", "___"} or (line.startswith("<!--") and line.endswith("-->")):
            flush()
            index += 1
            continue

        heading = _HEADING.match(line)
        if heading:
            flush()
            marks = heading.group(1)
            text = _TRAILING_HASHES.sub("", heading.group(2)).strip()
            level = 1 if len(marks) <= 2 else 2
            blocks.append(HeadingBlock(level=level, text=text))
            index += 1
            continue

        image = _IMAGE.match(line)
        if image:
            flush()
            figure, index = _figure(image, lines, index, base_dir)
            blocks.append(figure)
            continue

        buffer.append(line)
        index += 1

    flush()
    return blocks


def _figure(
    image: re.Match[str], lines: list[str], index: int, base_dir: Path
) -> tuple[FigureBlock, int]:
    title = image.group(1).strip()
    if not title:
        raise ValueError(f"Figure image is missing a title: {lines[index].strip()}")
    raw_path = image.group(2).strip()
    if raw_path.startswith("<") and raw_path.endswith(">"):
        raw_path = raw_path[1:-1].strip()
    if raw_path.startswith(("http://", "https://")):
        raise ValueError(
            "Figure images must be local files relative to the Markdown file, "
            f"not a URL ({raw_path})."
        )
    path = Path(raw_path)
    if not path.is_absolute():
        path = (base_dir / path).resolve()

    note_runs: list[InlineRun] | None = None
    cursor = index + 1
    probe = cursor
    while probe < len(lines) and not lines[probe].strip():
        probe += 1
    if probe < len(lines):
        note_match = _NOTE.match(lines[probe].strip())
        if note_match:
            note_lines = [note_match.group(1).strip()]
            probe += 1
            while probe < len(lines) and lines[probe].strip():
                candidate = lines[probe].strip()
                if _HEADING.match(candidate) or _IMAGE.match(candidate):
                    break
                note_lines.append(candidate)
                probe += 1
            note_text = " ".join(part for part in note_lines if part).strip()
            note_runs = parse_inlines(note_text) if note_text else []
            cursor = probe
            return FigureBlock(title=title, image_path=path, note_runs=note_runs), cursor

    return FigureBlock(title=title, image_path=path, note_runs=None), cursor


def _references(section: str) -> list[ReferenceEntry]:
    lines = section.splitlines()
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    if not lines:
        return []

    # A blank line between entries keeps wrapped lines together. With no blank
    # line, each line is its own reference.
    blocks: list[list[str]]
    if any(not line.strip() for line in lines):
        blocks = []
        current: list[str] = []
        for line in lines:
            if line.strip():
                current.append(line.strip())
            elif current:
                blocks.append(current)
                current = []
        if current:
            blocks.append(current)
    else:
        blocks = [[line.strip()] for line in lines if line.strip()]

    entries: list[ReferenceEntry] = []
    for block in blocks:
        text = " ".join(block).strip()
        if text:
            entries.append(ReferenceEntry(runs=parse_inlines(text)))
    return entries
