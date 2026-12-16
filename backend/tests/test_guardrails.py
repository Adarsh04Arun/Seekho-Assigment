import json

import pytest

from app import llm
from app.diagnosis.skill_map import MISCONCEPTIONS
from app.tutoring.guardrails import check_hint, quote, states_false_maths, unsafe_text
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
