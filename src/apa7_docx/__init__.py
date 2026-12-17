"""Build APA 7 student papers as Word documents from Markdown."""

from apa7_docx.config import APA_FONTS, PaperMetadata, StyleConfig
from apa7_docx.generator import generate

__all__ = ["APA_FONTS", "PaperMetadata", "StyleConfig", "generate", "__version__"]

__version__ = "0.1.0"
