"""Command line: apa7-docx assignment.md [-o out.docx] [--font ...] [--font-size 12] [--no-page-numbers]."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .config import APA7_FONTS
from .generator import generate
from .parser import ParseError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="apa7-docx",
        description="Convert a Markdown assignment into an APA 7 Word document.",
    )
    parser.add_argument("input", type=Path, help="Markdown file, e.g. assignment.md")
    parser.add_argument("-o", "--output", type=Path, default=None, help="Output .docx path (default: input with .docx)")
    parser.add_argument(
        "--font",
        default=None,
        help="Font name (default: frontmatter font, else Times New Roman). APA 7 options: " + ", ".join(APA7_FONTS),
    )
    parser.add_argument("--font-size", type=float, default=None, help="Font size in points (default: frontmatter font_size, else 12)")
    parser.add_argument("--no-page-numbers", action="store_true", help="Leave the top-right header page numbers out")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not args.input.is_file():
        print(f"apa7-docx: input file not found: {args.input}", file=sys.stderr)
        return 2
    try:
        out = generate(
            args.input,
            args.output,
            font=args.font,
            font_size=args.font_size,
            page_numbers=False if args.no_page_numbers else None,
        )
    except (ParseError, FileNotFoundError, ValueError) as exc:
        print(f"apa7-docx: {exc}", file=sys.stderr)
        return 1
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
