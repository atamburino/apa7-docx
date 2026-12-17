"""Convert Markdown assignments into APA 7 Word documents."""

from .config import APA7_FONTS, PaperMetadata, StyleConfig
from .generator import generate
from .parser import ParsedPaper, parse_markdown

__version__ = "0.1.0"

__all__ = [
    "APA7_FONTS",
    "PaperMetadata",
    "ParsedPaper",
    "StyleConfig",
    "generate",
    "parse_markdown",
]
