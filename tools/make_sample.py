#!/usr/bin/env python3
"""Rebuild the sample shown in the README from the example manuscript.

    python3 -m pip install -r skills/write-book/requirements.txt pymupdf
    python3 tools/make_sample.py

Writes docs/sample-book.pdf and docs/sample-pages.png. The story pictures and the picture cover are left out,
because their terms are not confirmed (see skills/write-book/assets/SOURCES.md). Diagrams are drawn from data.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import pymupdf
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
BOOK = ROOT / "skills" / "write-book"
PAGES = (6, 10, 14, 22)  # two measured diagrams, a number line, and worked solutions


def main() -> None:
    book = json.loads((BOOK / "references" / "example.json").read_text(encoding="utf-8"))
    book.pop("cover", None)
    for chapter in book["chapters"]:
        chapter.pop("art", None)
    book["credits"] = "Roman Hinglish mein ek kahaani. Naap waale chitra hisaab se banaye gaye hain."
    with tempfile.TemporaryDirectory() as tmp:
        source, made = Path(tmp) / "sample.json", Path(tmp) / "sample.pdf"
        source.write_text(json.dumps(book, ensure_ascii=False), encoding="utf-8")
        subprocess.run([sys.executable, "-B", str(BOOK / "scripts" / "paper.py"), str(source), str(made), "--print"],
                       check=True, stdout=subprocess.DEVNULL)
        data = made.read_bytes()
    docs = ROOT / "docs"
    docs.mkdir(exist_ok=True)
    (docs / "sample-book.pdf").write_bytes(data)

    pages = []
    for number in PAGES:
        drawn = pymupdf.open(stream=data, filetype="pdf")[number - 1].get_pixmap(dpi=110)
        pages.append(Image.frombytes("RGB", (drawn.width, drawn.height), drawn.samples))
    gap, (width, height) = 24, pages[0].size
    sheet = Image.new("RGB", (len(pages) * (width + gap) + gap, height + 2 * gap), "#d9d4c7")
    for index, page in enumerate(pages):
        sheet.paste(page, (gap + index * (width + gap), gap))
    sheet.quantize(128).save(docs / "sample-pages.png", optimize=True)


if __name__ == "__main__":
    main()
