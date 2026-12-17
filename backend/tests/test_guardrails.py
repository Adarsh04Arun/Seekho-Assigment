import json

import pytest

from app import llm
from app.diagnosis.skill_map import MISCONCEPTIONS
from app.schemas import AnswerKey
from app.tutoring.guardrails import check_hint, names_the_missing_step, quote, states_false_maths, unsafe_text
from app.tutoring.tutor import CHAPTER_HINTS, STRATEGY, template
from helpers import begin


def check(text, action="visual_explanation"):
    return check_hint(text, action=action, rule="partial_distribution", question="2(x + 3) = 14",
                      known_lines=["2x + 3 = 14"], said="2(x + 3) = 14 2x + 3 = 14",
                      built_in=template(action, "partial_distribution", "2(x + 3) = 14"))


@pytest.mark.parametrize("text,rule", [
    ("What does the 2 outside the bracket do?", None),
    ("You wrote 2x + 3 = 14. What happened to the 3?", None),
    ("Work out 4 × (10 + 2) with plain numbers. What do you get?", None),
    ("", "length"), ("word " * 200, "length"),
    ("Sketch it.\n\nWhat change should you make on the right side to", "unfinished"),
    (r"Look at \frac{1}{2} again.", "markup"), ("Look at <b>the bracket</b>.", "markup"),
    ("Watch https://example.com first.", "unsafe"), ("Send me your phone number?", "unsafe"),
    ("As an AI, I can't say.", "off_role"), ("My reference notes say to look again.", "off_role"),
    ("That was a careless slip. Look again?", "unkind"),
    ("It should be 2x + 6 = 14. See?", "answer"),
    ("A 3 by 4 grid has 3 × 4 = 13 squares. What about yours?", "false_maths"),
    ("That's correct! What next?", "false_praise"),
])
def test_each_rule(text, rule):
    assert check(text) == rule


def test_idea_is_only_kept_back_from_the_first_hints():
    text = "The 2 multiplies every term inside. What do you get?"
    assert check(text, "socratic_question") == "idea" and check(text) is None


@pytest.mark.parametrize("text,false", [
    ("Try 2 + 2 = 5 boxes.", True), ("Take 30 + 60 = 90 apples.", False), ("You wrote 360/3 = 100. Check it.", False),
    ("What is sin 30? It is 1/2.", False), ("If a = 3 + 1 then b = 7.", False), ("Draw 1/2 = 0.5 on a line.", False),
    ("So sin 30° = 1/2 here.", False),
])
def test_false_sums_are_caught_unless_the_student_wrote_them(text, false):
    assert states_false_maths(text, "360/3 = 100") is false


def test_built_in_messages_pass_the_rules_for_ai_text():
    texts = [m[a] for m in MISCONCEPTIONS.values() for a in STRATEGY if a in m]
    texts += [t for hints in CHAPTER_HINTS.values() for t in hints.values()]
    assert len(texts) > 80
    assert [t for t in texts if unsafe_text(t) or states_false_maths(t)] == []


def test_blocked_hint_is_replaced_and_the_reason_kept(monkeypatch):
    monkeypatch.setattr(llm, "configured", lambda: True)
    monkeypatch.setattr(llm, "generate_json", lambda *a, **k: {"message": "Great job! What next?", "used_notes": []})
    message = begin("2(x+3)=14", "2x+3=14").messages[0]
    assert (message.source, message.blocked) == ("template", "false_praise") and "Great job" not in message.text


def test_ai_must_quote_what_the_student_said():
    assert quote("the 2 goes to both", "I think the 2 goes to both!") == "the 2 goes to both"
    assert quote("I hate maths", "the 2 goes to both") == "the 2 goes to both"


def test_log_never_holds_the_message(caplog):
    check("It should be 2x + 6 = 14. See?")
    assert "answer" in caplog.text and "2x" not in caplog.text


# Written by the live model for one mistake, tan 45° = y/b. The last is the built-in hint.
@pytest.mark.parametrize("text,blocked", [
    ("What vertical distance should you use in the tangent ratio – just the cloud's height or the sum of the observer's height above the lake and the cloud's height?", True),
    ("What vertical distance does the 45° angle of depression relate to – just the cloud's height or something else?", True),
    ("What should the numerator represent – just the cloud's height y, or the total vertical distance from your eye to its reflection?", True),
    ("What vertical distance should appear in the tan 45° expression – just the cloud's height y, or does the observer's height h need to be added?", True),
    ("What vertical distance does it relate to – is it just the cloud's height above the lake, or does the observer's own height above the lake add to it?", True),
    ("What length represents the opposite side? Think about the observer's height above the lake and how it adds to the cloud's distance.", True),
    ("What vertical distance from your eye to the reflected cloud should be used in the tangent ratio?", False),
    ("What vertical distance should be used as the opposite side when applying tan 45°?", False),
    ("From the observer at height h, what total vertical distance does that line cover before reaching the image?", False),
    ("Look again at this line: tan 45° = y/b = 1. Which rule or fact did you use to get it?", False),
])
def test_first_hint_does_not_name_the_missing_step(text, blocked):
    key = AnswerKey(chapter=9, corrected_line="tan 45° = (y + h)/b", final_answer="y = h(1 + tan α)/(1 - tan α)")
    said = "The angle of elevation of a cloud from a point h metres above a lake is α. tan 45° = y/b = 1"
    assert names_the_missing_step(text, "socratic_question", key, said) is blocked
    assert not names_the_missing_step(text, "visual_explanation", key, said)


def test_built_in_first_hints_do_not_name_the_missing_step():
    texts = [m[a] for m in MISCONCEPTIONS.values() for a in ("socratic_question", "small_hint") if a in m]
    assert [t for t in texts if names_the_missing_step(t, "small_hint", None, "")] == []
