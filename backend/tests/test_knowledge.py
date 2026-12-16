import json

import pytest

from app import knowledge
from app.diagnosis.skill_map import MISCONCEPTIONS
from app.mathematics.parser import parse_line
from app.mathematics.transformations import equivalent

NOTES = json.loads((knowledge.DATA / "notes.json").read_text(encoding="utf-8"))
BOOK = [
    {"id": "b1", "title": "Roots", "place": "Book, page 1", "chapter": 4,
     "text": "A quadratic equation has at most two roots. Each solution of the equation keeps both sides equal, "
             "so find one solution and then look for another."},
    {"id": "b2", "title": "Parabola", "place": "Book, page 2", "chapter": 4, "text": "The graph of a quadratic is a parabola."},
]


@pytest.fixture(autouse=True)
def index(monkeypatch, tmp_path):
    """Tests use a stand-in book, whether or not a private index exists here."""
    def use(book):
        path = tmp_path / "book.json"
        path.write_text(json.dumps(book), encoding="utf-8")
        monkeypatch.setenv("TEXTBOOK_INDEX", str(path))
        knowledge.passages.cache_clear()
        knowledge._rarity.cache_clear()
    use([])
    yield use
    knowledge.passages.cache_clear()
    knowledge._rarity.cache_clear()


@pytest.mark.parametrize("note", NOTES, ids=lambda n: n["id"])
def test_notes_have_correct_maths_and_real_rules(note):
    assert note["rules"] and set(note["rules"]) <= MISCONCEPTIONS.keys()
    for before, after in note["checks"]:
        assert equivalent(parse_line(before), parse_line(after)), (before, after)


@pytest.mark.parametrize("rule", MISCONCEPTIONS.keys() - {"general"})
def test_every_mistake_has_a_note(rule):
    found = knowledge.search(rule, MISCONCEPTIONS[rule]["skills"][0], "2(x+3)=14")
    assert found and all(rule in n["rules"] for n in found)


def test_textbook_is_used_only_when_it_fits(index):
    index(BOOK)
    ids = lambda rule, skill, line: [p["id"] for p in knowledge.search(rule, skill, line)]
    assert "b1" in ids("lost_solution", "S5", "x^2=9")
    assert not {"b1", "b2"} & set(ids("partial_distribution", "S2", "2(x+3)=14"))


def test_works_without_a_textbook(monkeypatch, tmp_path):
    monkeypatch.setenv("TEXTBOOK_INDEX", str(tmp_path / "missing.json"))
    knowledge.passages.cache_clear()
    assert knowledge.search("lost_solution", "S5", "x^2=9")
