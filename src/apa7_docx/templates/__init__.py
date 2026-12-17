"""Document section renderers: cover page, body, and references."""

from .body import render as render_body
from .cover import render as render_cover
from .references import render as render_references
from .runs import add_hyperlink, add_runs

__all__ = [
    "add_hyperlink",
    "add_runs",
    "render_body",
    "render_cover",
    "render_references",
]
