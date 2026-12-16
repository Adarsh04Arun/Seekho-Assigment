import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "data"


def _load(name: str):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


_map = _load("skill_map.json")
SKILLS: dict[str, dict] = _map["skills"]
ITEMS: list[dict] = _map["items"]  # the Q-matrix: each item lists its required skills
PRACTICE: list[dict] = _load("practice.json")  # chapter questions with worked answers
MISCONCEPTIONS: dict[str, dict] = _load("misconceptions.json")
SCENARIOS: list[dict] = _load("demo_scenarios.json")
DEFAULT_PRIOR = {skill: info["prior"] for skill, info in SKILLS.items()}


def transfer_item(target: str, used: list[str], avoid: str) -> dict | None:
    """An unused item for the skill, never the question the student just saw."""
    from ..mathematics.parser import UnsupportedMath, parse_line
    from ..mathematics.transformations import line_key

    try:
        avoid_key = line_key(parse_line(avoid))
    except UnsupportedMath:
        avoid_key = None
    for item in ITEMS:
        if (item["target"] == target and item["id"] not in used
                and line_key(parse_line(item["expression"])) != avoid_key):
            return item
    return None
