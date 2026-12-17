"""Shared fixtures for APA 7 document tests."""

from __future__ import annotations

import struct
import zlib
from pathlib import Path

import pytest

SAMPLE = """---
title: Data Modeling for USDA Child Nutrition
author: Andrew Tamburino
institution: Southern New Hampshire University
course: CS-590 Database Design & Development
instructor: Ron Miller
date: December 2026
---

On this project, the *relational* model keeps **data integrity**.

## comparison of data modeling techniques

Each model would store these two data sets differently.

### scalability and accuracy

A 19-row lookup table stays in memory.

## entity-relationship diagram

![USDA child nutrition database entity-relationship diagram](erd.png)
Note. PK marks a primary key and FK marks a foreign key.

![second diagram](wide.png)

## References

Gliffy. (2025, August 15). *How to draw entity relationship diagrams (ERDs)*. https://www.gliffy.com/blog/how-to-draw-an-entity-relationship-diagram

IBM. (2024, December 17). *What is data modeling?* https://www.ibm.com/think/topics/data-modeling.
"""


def write_png(path: Path, width: int = 8, height: int = 8) -> None:
    """Write a valid RGB PNG without Pillow."""

    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    rows = b"".join(b"\x00" + (b"\x11\x22\x33" * width) for _ in range(height))
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(rows))
        + chunk(b"IEND", b"")
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)


@pytest.fixture
def paper(tmp_path: Path) -> Path:
    write_png(tmp_path / "erd.png", 8, 8)
    write_png(tmp_path / "wide.png", 2000, 4)
    (tmp_path / "assignment.md").write_text(SAMPLE, encoding="utf-8")
    return tmp_path
