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

`.github/workflows/build-docx.yml` is a reusable workflow. It can be called from another repo (`workflow_call`) or run by hand in this repo (`workflow_dispatch`, with a font dropdown).

Caller workflow for `cs590`, saved as `.github/workflows/docx.yml`:

```yaml
name: Build APA 7 docx

on:
  push:
    paths:
      - "**/assignment.md"
  workflow_dispatch:
    inputs:
      input_path:
        description: Markdown file to convert
        required: true
        type: string
        default: "week1/1-3-data-modeling/assignment.md"
      font:
        description: APA 7 font
        required: false
        type: choice
        default: "Times New Roman"
        options:
          - "Times New Roman"
          - "Calibri"
          - "Arial"
          - "Georgia"
          - "Lucida Sans Unicode"

jobs:
  build:
    uses: atamburino/apa7-docx/.github/workflows/build-docx.yml@main
    with:
      input_path: ${{ inputs.input_path || 'week1/1-3-data-modeling/assignment.md' }}
      font: ${{ inputs.font || 'Times New Roman' }}
      artifact_name: cs590-docx
```

If `apa7-docx` is private, the calling repo needs read access to it, and `pip install` from git inside Actions needs a token. A public `apa7-docx` avoids that.

The finished `.docx` is uploaded as a workflow artifact.

## Development

```bash
pip install -e ".[dev]"
pytest
```
