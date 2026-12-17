"""Reusable workflow and README caller snippet."""

from __future__ import annotations

from pathlib import Path

from apa7_docx.config import APA_FONTS

ROOT = Path(__file__).resolve().parents[1]


def test_reusable_workflow_supports_call_and_dispatch() -> None:
    workflow = (ROOT / ".github" / "workflows" / "build-docx.yml").read_text(encoding="utf-8")
    assert "workflow_call:" in workflow
    assert "workflow_dispatch:" in workflow
    assert "type: choice" in workflow
    assert 'default: "Times New Roman"' in workflow
    for font in APA_FONTS:
        assert font in workflow
    assert "upload-artifact@v4" in workflow
    assert "git+https://github.com/atamburino/apa7-docx.git" in workflow
    assert "dist/**/*.docx" in workflow


def test_readme_has_caller_snippet() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "**/assignment.md" in readme
    assert "workflow_dispatch:" in readme
    assert "type: choice" in readme
    assert "uses: atamburino/apa7-docx/.github/workflows/build-docx.yml@main" in readme
    assert "font:" in readme
    for font in APA_FONTS:
        assert font in readme
    assert 'apa7-docx assignment.md -o paper.docx --font "Times New Roman" --font-size 12' in readme
