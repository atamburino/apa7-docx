import json
import subprocess
from pathlib import Path

from apa7_docx.changed import main, output_names


def git(root: Path, *args: str) -> str:
    cmd = ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false", *args]
    return subprocess.run(cmd, cwd=root, check=True, capture_output=True, text=True).stdout.strip()


def commit(root: Path, files: dict[str, str]) -> str:
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "c")
    return git(root, "rev-parse", "HEAD")


def selected(root: Path, base: str, head: str, monkeypatch, capsys) -> list[str]:
    monkeypatch.chdir(root)
    assert main(["--base", base, "--head", head]) == 0
    return [item["input"] for item in json.loads(capsys.readouterr().out)]


def test_selects_only_affected_papers(tmp_path: Path, monkeypatch, capsys):
    git(tmp_path, "init", "-q")
    base = commit(tmp_path, {
        "week1/a/assignment.md": "![ERD](erd/a.png)\n",
        "week1/a/erd/a.png": "1",
        "week2/assignment.md": '![Chart](<../shared/c.png> "t")\n',
        "shared/c.png": "1",
        "week3/assignment.md": "text\n",
        "README.md": "x\n",
    })

    readme = commit(tmp_path, {"README.md": "y\n", "shared/unused.png": "1"})
    assert selected(tmp_path, base, readme, monkeypatch, capsys) == []

    image = commit(tmp_path, {"week1/a/erd/a.png": "2"})
    assert selected(tmp_path, readme, image, monkeypatch, capsys) == ["week1/a/assignment.md"]

    shared = commit(tmp_path, {"shared/c.png": "2"})
    assert selected(tmp_path, image, shared, monkeypatch, capsys) == ["week2/assignment.md"]

    (tmp_path / "week3/assignment.md").unlink()
    deleted = commit(tmp_path, {})
    assert selected(tmp_path, shared, deleted, monkeypatch, capsys) == []


def test_output_names_are_unique():
    papers = ["assignment.md", "week1/a b/assignment.md", "week1-a-b/assignment.md"]
    assert output_names(papers) == ["assignment.docx", "week1-a-b.docx", "week1-a-b-2.docx"]
