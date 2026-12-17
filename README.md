# apa7-docx

Turn a Markdown assignment into an APA 7 Word document: student title page, double-spaced body, Level 1 and Level 2 headings, figures with notes, top-right page numbers, and a References page with hanging indents and clickable links.

The formatting follows the script used for the CS-590 Activity 1-3 paper. The default font is Times New Roman 12 pt.

## Install

```bash
pip install git+https://github.com/atamburino/apa7-docx.git
```

## Command line

```bash
apa7-docx assignment.md
apa7-docx assignment.md -o "cs590 Activity 1-3 - Tamburino.docx" --font Calibri
apa7-docx assignment.md --font-size 12 --no-page-numbers
```

Without `-o`, the `.docx` is written next to the Markdown file with the same name.

## Python

```python
from apa7_docx import StyleConfig, generate

generate("assignment.md", "assignment.docx")
generate("assignment.md", style=StyleConfig(font_name="Calibri"))
```

Font choice, in order of priority:

1. `--font` on the command line, or `font=` / `style=` in Python
2. `font:` in the Markdown frontmatter
3. Times New Roman

## assignment.md format

Put the cover page details in YAML frontmatter:

```markdown
---
title: Data Modeling for USDA Child Nutrition
author: Andrew Tamburino
institution: Southern New Hampshire University
course: CS-590 Database Design & Development
instructor: Ron Miller
date: December 2026
# optional
# short_title: Data Modeling
# font: Calibri
# font_size: 12
---

Opening paragraph of the paper.

## Comparison of Data Modeling Techniques

A Level 1 heading is written with `##`. It comes out centered and bold.

### A Level 2 Heading

A Level 2 heading is written with `###`. It comes out left-aligned and bold.

Use *italics* and **bold** inline.

![USDA Child Nutrition Database Entity-Relationship Diagram](erd/cs590-1-3-erd.png)

*Note.* PK marks a primary key and FK marks a foreign key.

## References

Gliffy. (2025, August 15). *How to draw entity relationship diagrams (ERDs)*. https://www.gliffy.com/blog/how-to-draw-an-entity-relationship-diagram

IBM. (2024, December 17). *What is data modeling?* https://www.ibm.com/think/topics/data-modeling
```

Markdown rules:

- `## Heading` becomes an APA Level 1 heading (centered, bold). `### Heading` becomes Level 2 (left, bold).
- A line with only `![Figure title](image.png)` becomes a figure. Image paths are relative to the Markdown file. Figures are numbered in order. A `Note. ...` or `*Note.* ...` line right after the image becomes the figure note.
- A `**Figure 1**` label or an italic caption line placed above the image is skipped, since the figure block adds its own label and title. This keeps existing CS-590 `assignment.md` files working.
- `## References` starts the references. Each entry becomes a hanging-indent paragraph, `*italics*` are kept, and URLs become clickable links.
- Existing CS-590 drafts that use a title block (`# Title`, the five cover lines, then `---`) instead of YAML frontmatter are also accepted.

## GitHub Actions

`.github/workflows/build-docx.yml` is a reusable workflow. On a pull request it builds every `assignment.md` that changed, or whose images changed, and comments a download link for each `.docx` on the PR. Later pushes update the same comment.

Save this in your school repo as `.github/workflows/docx.yml`:

```yaml
name: Build APA 7 docx

on:
  pull_request:
    paths:
      - "**/assignment.md"
      - "**/*.png"
      - "**/*.jpg"
      - "**/*.jpeg"
      - "**/*.gif"

permissions:
  contents: read
  pull-requests: write

concurrency:
  group: docx-${{ github.ref }}
  cancel-in-progress: true

jobs:
  build:
    uses: atamburino/apa7-docx/.github/workflows/build-docx.yml@main
```

Notes:

- Only files named `assignment.md` are built on pull requests.
- The comparison covers the whole pull request, so every run lists all of its papers.
- Each `.docx` is named after its folder, for example `week1-1-3-data-modeling.docx`.
- Download links need a GitHub sign-in and expire with the artifact (90 days by default).
- Pull requests from forks are built but not commented on.
- To build a single file instead, pass `with: input_path: path/to/file.md`.

## Development

```bash
pip install -e ".[dev]"
pytest
```
