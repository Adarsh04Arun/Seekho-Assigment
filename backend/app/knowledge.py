"""Find teaching notes that fit a diagnosed mistake (the retrieval half of RAG).

Two sources share one BM25 keyword search: original notes that ship with the
app, and an optional private textbook index made by build_index.py. The server
already knows the mistake and the skill, so the query is precise and a vector
database would add hosting without much gain.
"""
import json
import math
import os
import re
from collections import Counter
from functools import cache
from pathlib import Path

from .diagnosis.skill_map import MISCONCEPTIONS, SKILLS
from .mathematics.parser import X, UnsupportedMath, parse_line, to_expr

DATA = Path(__file__).resolve().parents[1] / "data"
NOTES_PLACE = "Tutor notes"
STOP = set("""a an and are as at be been both but by can do does each for from get give has have how if in into is it
its let make more must not of on one only or other same so some such than that the their them then there these they this
to two up use used was we what when which will with would you your appears number term terms line""".split())


def private_index() -> Path:
    return Path(os.getenv("TEXTBOOK_INDEX") or DATA / "private" / "ncert_index.json")


def tokens(text: str) -> list[str]:
    words = re.findall(r"[a-z]{3,}", text.lower())
    return [re.sub(r"(ing|ed|es|s)$", "", w) if len(w) > 5 else w for w in words if w not in STOP]


@cache
def passages() -> list[dict]:
    notes = json.loads((DATA / "notes.json").read_text(encoding="utf-8"))
    notes += json.loads((DATA / "chapter_notes.json").read_text(encoding="utf-8"))
    found = [{**n, "place": NOTES_PLACE} for n in notes]
    if private_index().exists():
        found += json.loads(private_index().read_text(encoding="utf-8"))
    for p in found:
        p["terms"] = Counter(tokens(f"{p['title']} {p['title']} {p['text']}"))
    return found


@cache
def _rarity() -> dict[str, float]:
    everything = passages()
    seen = Counter(t for p in everything for t in p["terms"])
    return {t: math.log(1 + (len(everything) - n + 0.5) / (n + 0.5)) for t, n in seen.items()}


def _score(query: set[str], passage: dict, average: float) -> float:
    length = sum(passage["terms"].values())
    return sum(_rarity().get(t, 0) * f * 2.5 / (f + 1.5 * (0.25 + 0.75 * length / average))
               for t in query if (f := passage["terms"][t]))


def _rank(query: set[str], candidates: list[dict], limit: int) -> list[dict]:
    everything = passages()
    average = sum(sum(p["terms"].values()) for p in everything) / len(everything)
    return sorted(candidates, key=lambda p: _score(query, p, average), reverse=True)[:limit]


def search_text(text: str, chapter: int | None = None, limit: int = 2, textbook: int = 0) -> list[dict]:
    """Chapter notes for free text, plus textbook passages from the same chapter if indexed."""
    query = set(tokens(text))
    own = [p for p in passages() if p["place"] == NOTES_PLACE and p.get("chapter") and chapter in (None, p["chapter"])
           and (chapter or query & p["terms"].keys())]
    found = _rank(query, own, limit)
    if chapter and textbook:
        found += _rank(query, [p for p in passages() if p["place"] != NOTES_PLACE and p.get("chapter") == chapter
                               and len(query & p["terms"].keys()) >= 3], textbook)
    return found


def _chapter(line: str) -> int | None:
    """The Class 10 chapter for an equation in one variable. Linear ones and expanding brackets come in earlier classes."""
    try:
        parsed = parse_line(line)
    except UnsupportedMath:
        return None
    if parsed.kind != "equation" or len(parsed.parts) != 1:
        return None
    left, right = parsed.parts[0]
    gap = (to_expr(left) - to_expr(right)).expand()
    degree = gap.as_poly(X).degree() if gap.has(X) else 0
    return 4 if degree == 2 else 2 if degree > 2 else None


def search(rule: str, skill: str, line: str, notes: int = 2) -> list[dict]:
    """Up to `notes` teaching notes on the mistake, plus one textbook passage if the book covers the topic."""
    info = MISCONCEPTIONS[rule]
    query = set(tokens(f"{info['title']} {info['explanation']} {SKILLS[skill]['name']}"))
    found = _rank(query, [p for p in passages() if rule in p.get("rules", ())], notes)
    if chapter := _chapter(line):
        # A book explains methods and never mistakes. The notes just found describe the right method, so search with them.
        method = " ".join(f"{n['title']} {n['text']}" for n in found)
        found += search_text(f"{SKILLS[f'C{chapter}']['name']} {method}", chapter, limit=0, textbook=1)
    return found
