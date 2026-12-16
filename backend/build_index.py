"""Build a private search index from NCERT Class 10 maths PDFs.

    uv run --no-project --with pymupdf python build_index.py ../ncert-10

The result goes to data/private/, which git ignores. NCERT does not allow its
textbooks to be republished, so do not deploy this file without permission.
"""
import json
import re
import sys
from pathlib import Path

import pymupdf

CHAPTERS = {f"jemh1{i:02}": title for i, title in enumerate([
    "Real Numbers", "Polynomials", "Pair of Linear Equations in Two Variables", "Quadratic Equations",
    "Arithmetic Progressions", "Triangles", "Coordinate Geometry", "Introduction to Trigonometry",
    "Some Applications of Trigonometry", "Circles", "Areas Related to Circles", "Surface Areas and Volumes",
    "Statistics", "Probability"], 1)}
OUT = Path(__file__).parent / "data" / "private" / "ncert_index.json"
WORDS = 130
BROKEN = "\ufffd"  # marks maths that did not survive extraction
# The book sets operators and Greek letters in a private symbol font.
SYMBOLS = {0xF02B: "+", 0xF02D: "−", 0xF03D: "=", 0xF0B4: "×", 0xF0B9: "≠", 0xF0B8: "÷", 0xF061: "α",
           0xF062: "β", 0xF067: "γ", 0xF0B0: "°", 0xF0A3: "≤", 0xF0B3: "≥", 0xF05C: "∴", 0xF028: "(", 0xF029: ")"}
POWERS = str.maketrans("0123456789n", "⁰¹²³⁴⁵⁶⁷⁸⁹ⁿ")


def page_lines(page) -> list[str]:
    lines = []
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            text = ""
            for span in line["spans"]:
                piece = span["text"].translate(SYMBOLS)
                piece = re.sub("[\ue000-\uf8ff]", BROKEN, piece)
                # Plain extraction turns x² into x2, which reads as a different sum.
                if span["flags"] & pymupdf.TEXT_FONT_SUPERSCRIPT and piece.strip():
                    attached = re.search(r"[\w)]$", text) and re.fullmatch(r"[0-9n]+\s*", piece)
                    # A raised number on its own is the top of a stacked fraction.
                    piece = piece.translate(POWERS) if attached else BROKEN
                text += piece
            lines.append(" ".join(text.split()))
    return lines


def chunks(pdf: Path, title: str):
    number = int(pdf.stem[-2:])
    section, page_number, words, in_exercise = title, None, [], False

    def flush(page):
        nonlocal words
        text, words = " ".join(words), []
        # A passage with wrong maths is worse than none, so broken ones are dropped.
        broken = BROKEN in text or re.search(r"[=,] \d+ \d+\b", text)
        if not broken and len(text.split()) >= 30 and sum(c.isalpha() for c in text) > 0.5 * len(text):
            yield {"title": section, "chapter": number, "place": f"NCERT Class 10 Maths, Chapter {number}, page {page}", "text": text}

    for page in pymupdf.open(pdf):
        lines = page_lines(page)
        found = [int(l) for l in lines[:4] if re.fullmatch(r"\d{1,3}", l)] or [
            int(m[1]) for l in lines[:4] if (m := re.fullmatch(r"(?:(?=\d)(\d{1,3}) MATHEMATICS)", l))] or [
            int(m[1]) for l in lines[:4] if (m := re.search(r"[A-Z] (\d{1,3})$", l))]
        new_page = found[0] if found else (page_number or 0) + 1
        if words and page_number:
            yield from flush(page_number)
        page_number = new_page
        for line in lines:
            if not line or line.startswith("Reprint") or re.fullmatch(r"[\d ]*(MATHEMATICS|[A-Z ,]{8,})[\d ]*|\d{1,3}", line):
                in_exercise = in_exercise or line.startswith("EXERCISE")
                continue
            if heading := re.match(rf"{number}\.\d+ +([A-Z].*)", line):
                yield from flush(page_number)
                section, in_exercise = heading[1], False
                continue
            if line.startswith("EXERCISE"):
                yield from flush(page_number)
                in_exercise = True
            if in_exercise:
                continue
            if words and re.match(r"(Example \d+|Remark|Step 1)\b", line):
                yield from flush(page_number)
            words += line.split()
            if len(words) >= WORDS:
                yield from flush(page_number)
    yield from flush(page_number)


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    index = []
    for stem, title in CHAPTERS.items():
        pdf = Path(sys.argv[1]) / f"{stem}.pdf"
        if not pdf.exists():
            sys.exit(f"{pdf} is missing.")
        index += chunks(pdf, title)
    index = [{"id": f"ncert-{i}", **c} for i, c in enumerate(index, 1)]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(index)} passages written to {OUT}")


if __name__ == "__main__":
    main()
