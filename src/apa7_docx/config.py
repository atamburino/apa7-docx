"""Public metadata and style options for an APA 7 student paper."""

from __future__ import annotations

from dataclasses import dataclass

# APA 7 accepts these typefaces. Times New Roman at 12 pt is the package default.
APA_FONTS: tuple[str, ...] = (
    "Times New Roman",
    "Calibri",
    "Arial",
    "Georgia",
    "Lucida Sans Unicode",
)

DEFAULT_FONT = "Times New Roman"
DEFAULT_FONT_SIZE_PT = 12.0

# Sizes named in the APA 7 manual. Applied only when a caller sets font_size.
APA_RECOMMENDED_SIZE_PT: dict[str, float] = {
    "Times New Roman": 12,
    "Calibri": 11,
    "Arial": 11,
    "Georgia": 11,
    "Lucida Sans Unicode": 10,
}


def normalize_font(name: str) -> str:
    """Return the canonical APA 7 font name, or raise ``ValueError``."""
    key = " ".join(str(name).strip().lower().split())
    for font in APA_FONTS:
        if font.lower() == key:
            return font
    allowed = ", ".join(APA_FONTS)
    raise ValueError(f"Unsupported font {name!r}. Choose an APA 7 font: {allowed}.")


def _font_size(value: object) -> float:
    try:
        size = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError) as exc:
        raise ValueError(f"font_size must be a number of points, got {value!r}.") from exc
    if not 1 <= size <= 96:
        raise ValueError(f"font_size must be between 1 and 96 points, got {size:g}.")
    return size


@dataclass
class PaperMetadata:
    """Student title-page fields.

    ``None`` means the field was not set. On the title page, an empty or missing
    line is omitted. ``title`` is required by the time a document is generated.
    """

    title: str | None = None
    author: str | None = None
    institution: str | None = None
    course: str | None = None
    instructor: str | None = None
    date: str | None = None


@dataclass
class StyleConfig:
    """Optional APA 7 formatting overrides.

    A field left as ``None`` falls through to YAML frontmatter and then to the
    built-in default: Times New Roman, 12 pt, page numbers on.
    """

    font_name: str | None = None
    font_size_pt: float | None = None
    page_numbers: bool | None = None

    def __post_init__(self) -> None:
        if self.font_name is not None:
            self.font_name = normalize_font(self.font_name)
        if self.font_size_pt is not None:
            self.font_size_pt = _font_size(self.font_size_pt)
        if self.page_numbers is not None and not isinstance(self.page_numbers, bool):
            raise ValueError(
                f"page_numbers must be true or false, got {self.page_numbers!r}."
            )


@dataclass(frozen=True)
class ResolvedStyle:
    """Style values after frontmatter and overrides have been merged."""

    font_name: str
    font_size_pt: float
    page_numbers: bool
