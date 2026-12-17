import re

from app import prompts
from app.general import CHECK


def test_every_prompt_is_listed_and_not_empty():
    listed = (prompts.FOLDER / "README.md").read_text(encoding="utf-8")
    files = [f for f in prompts.FOLDER.iterdir() if f.suffix in (".md", ".json") and f.name != "README.md"]
    assert len(files) == 9
    for file in files:
        assert file.stat().st_size > 50 and f"`{file.name}`" in listed


def test_chapter_names_are_filled_in():
    assert "14 Probability" in CHECK and not re.search(r"\{\w+\}", CHECK)
