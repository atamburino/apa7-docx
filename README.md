# apa7-docx

`apa7-docx` turns an assignment written in Markdown into an APA 7 student paper (`.docx`). It is a small installable library and a reusable GitHub Actions workflow, so a coursework repository can build the paper without copying the formatter.

The default typeface is **Times New Roman, 12 pt**. Calibri, Arial, Georgia, and Lucida Sans Unicode are also accepted. Page numbers sit at the top right of every page, including the title page.

## Install

```bash
pip install git+https://github.com/atamburino/apa7-docx.git
```

## Command line

```bash
apa7-docx assignment.md -o paper.docx --font "Times New Roman" --font-size 12
```

`--font` and `--font-size` override YAML frontmatter. Omit them to keep the file's font, or Times New Roman 12 pt when the file does not name one. `--no-page-numbers` turns the header number off.

APA 7's recommended sizes for the other fonts are Calibri 11 pt, Arial 11 pt, Georgia 11 pt, and Lucida Sans Unicode 10 pt. Pass `--font-size` when you want one of those sizes; the tool does not change the size unless you set it.

```bash
apa7-docx assignment.md -o paper.docx --font Calibri --font-size 11
```

## Markdown

The file starts with YAML frontmatter. Body paragraphs follow. `##` headings are APA Level 1 and `###` headings are APA Level 2 (`#` is also Level 1). A figure is an image on its own line; a `Note.` line directly under it becomes the figure note. `## References` starts the reference list. Separate references with a blank line (or put each reference on its own line). `*italics*` and `**bold**` work in the body, notes, and references. `http://` and `https://` URLs in the reference list are clickable.

```markdown
---
title: Sample APA 7 Paper
author: Andrew Tamburino
institution: Southern New Hampshire University
course: CS-590 Database Design & Development
instructor: Ron Miller
date: December 2026
font: Times New Roman
font_size: 12
page_numbers: true
---

Inline *italics* and **bold** are preserved.

## comparison of storage models

A relational table keeps one fact in one place.

### why the keys matter

The foreign key refuses a value that has no definition.

## entity-relationship diagram

![Sample entity-relationship diagram](figures/erd.png)
Note. The crow's foot marks the many side of the relationship.

## References

American Psychological Association. (2020). *Publication manual of the American Psychological Association* (7th ed.). https://doi.org/10.1037/0000165-000
```

Image paths are relative to the Markdown file. A ready-to-build copy of this shape lives in [`examples/assignment.md`](examples/assignment.md).

Optional frontmatter keys are `font`, `font_size` (or `font-size`), and `page_numbers`.

## What the Word file contains

- Student title page: four double-spaced blank lines, then the centered bold title, author, institution, course, instructor, and date, then a page break. Empty metadata lines are skipped.
- Page 2 opens with the same title, bold and centered.
- One-inch margins. Normal text is double-spaced with 0 pt before and after. Body paragraphs have a 0.5-inch first-line indent.
- Level 1 headings are centered, bold, Title Case, and kept with the next paragraph. Level 2 headings are flush left, bold, Title Case, and kept with the next paragraph.
- Figures: bold `Figure N`, italic title, a centered single-spaced image no wider than 6.5 inches, then an italic `Note.` label and the note text.
- References start on a new page. The heading is bold and centered. Each entry is double-spaced with a 0.5-inch hanging indent. Italic spans stay italic, and web addresses are Word hyperlinks.
- The page number is a PAGE field in the header, flush right. It is on by default.

Headings and figure titles are rendered in APA title case. The paper title is used as written in the frontmatter. Acronyms that already contain two or more capitals, such as `USDA`, are left as written.

## Library

```python
from apa7_docx import PaperMetadata, StyleConfig, generate

generate("assignment.md", "paper.docx")
generate(
    "assignment.md",
    "paper.docx",
    style=StyleConfig(font_name="Calibri", font_size_pt=11),
)
generate("assignment.md", "paper.docx", font="Georgia", page_numbers=False)
```

`generate(source, output, ...)` returns the output path. Style precedence, from highest to lowest, is the `font` / `font_size` / `page_numbers` arguments, then fields set on `StyleConfig`, then YAML frontmatter, then Times New Roman 12 pt with page numbers. A `PaperMetadata` argument overrides frontmatter for any field you set.

## GitHub Actions

[`.github/workflows/build-docx.yml`](.github/workflows/build-docx.yml) is a reusable workflow (`workflow_call`) and can also be run by hand from the Actions tab (`workflow_dispatch`). The manual run has a font dropdown. The job installs this package, converts every Markdown file matched by `source`, and uploads the `.docx` files in `dist/` as an artifact.

Workflow inputs override frontmatter, the same way the CLI flags do. The font choices are Times New Roman (the default), Calibri, Arial, Georgia, and Lucida Sans Unicode.

Paste this into a coursework repository (for example `cs590`) as `.github/workflows/assignment-docx.yml`. It builds on every push that touches an `assignment.md` file, and it can also be run manually with the font dropdown. The selected font is passed into `workflow_call`.

```yaml
name: Build APA 7 assignment

on:
  push:
    paths:
      - "**/assignment.md"
  workflow_dispatch:
    inputs:
      font:
        description: APA 7 font
        type: choice
        required: true
        default: "Times New Roman"
        options:
          - Times New Roman
          - Calibri
          - Arial
          - Georgia
          - Lucida Sans Unicode

permissions:
  contents: read

jobs:
  build-docx:
    uses: atamburino/apa7-docx/.github/workflows/build-docx.yml@main
    with:
      source: "**/assignment.md"
      font: ${{ (github.event_name == 'workflow_dispatch' && inputs.font) || 'Times New Roman' }}
```

On a push, the expression selects Times New Roman. On a manual run, it selects the dropdown value. Add `font_size: "11"` under `with:` when the paper should not stay at 12 pt.

## Development

```bash
python -m pip install -e ".[dev]"
pytest
```
