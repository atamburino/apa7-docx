"""The apa7-docx console script."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

from docx import Document
from docx.shared import Pt

from apa7_docx.cli import main


def _script() -> Path:
    beside_python = Path(sys.executable).parent / "apa7-docx"
    if beside_python.is_file():
        return beside_python
    found = shutil.which("apa7-docx")
    if found:
        return Path(found)
    user_script = Path.home() / ".local" / "bin" / "apa7-docx"
    assert user_script.is_file(), "apa7-docx console script is not installed"
    return user_script


def test_cli_builds_docx_with_font_override(paper: Path, tmp_path: Path) -> None:
    destination = tmp_path / "paper.docx"
    source = paper / "assignment.md"
    assert main([str(source), "-o", str(destination), "--font", "Calibri", "--font-size", "11"]) == 0
    document = Document(destination)
    assert document.styles["Normal"].font.name == "Calibri"
    assert document.styles["Normal"].font.size == Pt(11)
    assert document.paragraphs[4].text == "Data Modeling for USDA Child Nutrition"
    assert "PAGE" in document.sections[0].header._element.xml


def test_cli_script_no_page_numbers_and_help(paper: Path, tmp_path: Path) -> None:
    script = _script()
    destination = tmp_path / "paper.docx"
    completed = subprocess.run(
        [
            str(script),
            str(paper / "assignment.md"),
            "-o",
            str(destination),
            "--font",
            "Times New Roman",
            "--font-size",
            "12",
            "--no-page-numbers",
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, completed.stderr
    assert str(destination) in completed.stdout
    document = Document(destination)
    assert document.styles["Normal"].font.name == "Times New Roman"
    assert "PAGE" not in document.sections[0].header._element.xml

    module = subprocess.run(
        [sys.executable, "-m", "apa7_docx", "--help"],
        check=False,
        capture_output=True,
        text=True,
    )
    assert module.returncode == 0
    assert "Times New Roman" in module.stdout
    assert "--font-size" in module.stdout

    missing = subprocess.run(
        [str(script), str(tmp_path / "missing.md")],
        check=False,
        capture_output=True,
        text=True,
    )
    assert missing.returncode == 1
    assert "file not found" in missing.stderr


def test_example_assignment_builds(tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[1]
    destination = generate_example(root, tmp_path)
    document = Document(destination)
    assert document.styles["Normal"].font.name == "Times New Roman"
    assert any(paragraph.text == "Sample APA 7 Paper" for paragraph in document.paragraphs)
    assert any(paragraph.text == "Figure 1" for paragraph in document.paragraphs)
    assert any(paragraph.text == "References" for paragraph in document.paragraphs)


def generate_example(root: Path, tmp_path: Path) -> Path:
    from apa7_docx import generate

    return generate(root / "examples" / "assignment.md", tmp_path / "sample.docx")
