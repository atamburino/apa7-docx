"""Work out which papers a workflow run should build, printed as JSON."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
from pathlib import Path

from .parser import _IMAGE_RE

PAPER_NAME = "assignment.md"


def _git_paths(root: Path, *args: str) -> list[str]:
    out = subprocess.run(["git", *args, "-z"], cwd=root, check=True, capture_output=True).stdout
    return [p for p in out.decode("utf-8").split("\0") if p]


def _image_paths(root: Path, paper: str) -> set[str]:
    """Repo-relative paths of the images a paper references."""
    folder = os.path.dirname(paper)
    found = set()
    for line in (root / paper).read_text(encoding="utf-8-sig", errors="replace").splitlines():
        if match := _IMAGE_RE.match(line.strip()):
            found.add(Path(os.path.normpath(os.path.join(folder, match.group("src")))).as_posix())
    return found


def select_papers(changed: list[str], papers: list[str], root: Path) -> list[str]:
    """Papers that changed themselves, or that use an image that changed."""
    touched = set(changed)
    return sorted(p for p in papers if p in touched or touched & _image_paths(root, p))


def output_names(papers: list[str]) -> list[str]:
    """A unique .docx file name per paper, taken from its folder path."""
    names: list[str] = []
    for paper in papers:
        folder = Path(paper).parent.as_posix()
        stem = Path(paper).stem if folder == "." else folder
        stem = re.sub(r"[^A-Za-z0-9._-]+", "-", stem).strip("-.") or "assignment"
        name, n = f"{stem}.docx", 2
        while name in names:
            name, n = f"{stem}-{n}.docx", n + 1
        names.append(name)
    return names


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", default="", help="build this one file instead of diffing")
    ap.add_argument("--output", default="", help="output path, only with --input")
    ap.add_argument("--base", default="", help="base commit of the pull request")
    ap.add_argument("--head", default="", help="head commit of the pull request")
    args = ap.parse_args(argv)
    root = Path.cwd()

    if args.input:
        papers = [args.input]
    elif args.base and args.head:
        changed = _git_paths(root, "diff", "--name-only", "--no-renames", f"{args.base}...{args.head}")
        tracked = [p for p in _git_paths(root, "ls-files") if Path(p).name == PAPER_NAME]
        papers = select_papers(changed, tracked, root)
    else:
        ap.error("give --input, or run on a pull request so --base and --head are set")

    outputs = [args.output] if args.input and args.output else output_names(papers)
    print(json.dumps([{"input": i, "output": o} for i, o in zip(papers, outputs)]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
