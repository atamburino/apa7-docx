"""Command-line entry point for ``apa7-docx``."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from apa7_docx import __version__
from apa7_docx.config import APA_FONTS, APA_RECOMMENDED_SIZE_PT
from apa7_docx.generator import generate


def build_parser() -> argparse.ArgumentParser:
    fonts = ", ".join(APA_FONTS)
    recommended = ", ".join(
        f"{name} {size:g} pt" for name, size in APA_RECOMMENDED_SIZE_PT.items()
    )
    parser = argparse.ArgumentParser(
        prog="apa7-docx",
        description="Build an APA 7 student paper .docx from Markdown with YAML frontmatter.",
        epilog=(
            "Examples:\n"
            "  apa7-docx assignment.md -o paper.docx\n"
            '  apa7-docx assignment.md -o paper.docx --font "Times New Roman" --font-size 12\n'
            "  apa7-docx assignment.md -o paper.docx --font Calibri --font-size 11\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("source", help="Markdown file to convert")
    parser.add_argument(
        "-o",
        "--output",
        help="Output .docx path (default: the source path with a .docx suffix)",
    )
    parser.add_argument(
        "--font",
        default=None,
        help=(
            "APA 7 font. Overrides frontmatter. "
            f"Default: Times New Roman. Choices: {fonts}."
        ),
    )
    parser.add_argument(
        "--font-size",
        type=float,
        default=None,
        help=(
            "Font size in points. Overrides frontmatter. Default: 12. "
            f"APA 7 sizes: {recommended}."
        ),
    )
    pages = parser.add_mutually_exclusive_group()
    pages.add_argument(
        "--page-numbers",
        dest="page_numbers",
        action="store_const",
        const=True,
        help="Show a top-right page number on every page (the default).",
    )
    pages.add_argument(
        "--no-page-numbers",
        dest="page_numbers",
        action="store_const",
        const=False,
        help="Omit page numbers.",
    )
    parser.add_argument("--version", action="version", version=f"apa7-docx {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    source = Path(args.source)
    if not source.is_file():
        print(f"apa7-docx: file not found: {source}", file=sys.stderr)
        return 1
    output = Path(args.output) if args.output else source.with_suffix(".docx")
    try:
        destination = generate(
            source,
            output,
            font=args.font,
            font_size=args.font_size,
            page_numbers=args.page_numbers,
        )
    except (OSError, ValueError) as exc:
        print(f"apa7-docx: {exc}", file=sys.stderr)
        return 1
    print(destination)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
