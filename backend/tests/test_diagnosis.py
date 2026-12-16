import json
from pathlib import Path

import pytest

from app.diagnosis.cognitive_model import estimate
from app.diagnosis.skill_map import ITEMS, MISCONCEPTIONS
from app.mathematics.parser import parse_line
from app.mathematics.transformations import is_finished
from app.schemas import Action, Evidence
from tests.helpers import begin

CASES = json.loads((Path(__file__).parents[1] / "data" / "test_cases.json").read_text(encoding="utf-8"))
KNOWN_GAPS = {"C24"}


@pytest.mark.parametrize("case", [
    pytest.param(c, id=c["id"], marks=pytest.mark.xfail(strict=True) if c["id"] in KNOWN_GAPS else ())
    for c in CASES])
def test_annotated_cases(case):
    found = begin(case["question"], *case["steps"]).diagnosis
    assert (found.first_suspected_step, found.error_category) == (case["step"], case["category"])
    if case["skill"]:
        assert found.affected_skills[0] == case["skill"]


def test_uncertain_cause_asks_before_explaining():
    session = begin("5x+3=2x+9", "7x=12")
    assert session.diagnosis.requires_clarification
    assert session.action.action == "socratic_question"
    assert session.state.mastery == session.state.prior  # no evidence, no change


def test_library_covers_every_action():
    actions = set(Action.__args__) - {"independent_practice", "human_support", "worked_solution"}
    for rule, info in MISCONCEPTIONS.items():
        assert actions <= info.keys(), rule


def test_items_are_readable_and_unsolved():
    for item in ITEMS:
        assert not is_finished(parse_line(item["expression"])), item["id"]


PRIOR = {s: 0.5 for s in ("S1", "S2", "S3", "S4", "S5", "S6")}


def seen(correct, weight=1.0, guess=0.2):
    return Evidence(skills=["S2"], correct=correct, guess=guess, slip=0.1, weight=weight, note="")


def test_model_matches_bayes_by_hand():
    assert estimate(PRIOR, [seen(True)])["S2"] == pytest.approx(0.9 / 1.1, abs=1e-3)
    assert estimate(PRIOR, [seen(False)])["S2"] == pytest.approx(0.1 / 0.9, abs=1e-3)
    assert estimate(PRIOR, [seen(False)])["S5"] == pytest.approx(0.5, abs=1e-3)


def test_uncertain_and_hinted_evidence_count_less():
    assert estimate(PRIOR, [seen(False)])["S2"] < estimate(PRIOR, [seen(False, 0.3)])["S2"] < 0.5
    assert estimate(PRIOR, [seen(True)])["S2"] > estimate(PRIOR, [seen(True, guess=0.4)])["S2"] > 0.5
