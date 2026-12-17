import json

import pytest

from app import knowledge, llm
from app.diagnosis.skill_map import PRACTICE
from app.mathematics.numeric import NotNumeric, check_line, evaluate, solve_pair
from app.schemas import AnswerKey, ExtractedProblem, MathStep
from app.scope import BeyondClass10, check_scope
from app.session import respond, start
from app.tutoring.guardrails import reveals_key
from app.tutoring.tutor import CHAPTER_HINTS, template

LOAD = lambda name: json.loads((knowledge.DATA / name).read_text(encoding="utf-8"))


@pytest.mark.parametrize("text,expected", [
    ("Area = 22/7 × 7 × 7 = 154 cm²", True), ("= 22/7 * 49 = 144", False), ("sin 30° + cos 60° = 1", True),
    ("tan 45° = 0", False), ("sin² 30 + cos² 30 = 1", True), ("mean = 1234/30 = 41.13", True), ("13 × 12 = 146", False),
    ("h = 30√3 = 51.96 m", True), ("5 = 0, so there is no solution", None), ("5 = 0", None), ("2 × 3 = 6 ≠ 7", None),
    ("3/4√2 = 3√2/8", True), ("1/2√3 = 0.87", True), ("3/4√2 = 5√2/8", False), ("tan 30 = 1/√3 so 3 + 4 = 7", True), ("tan 45 = 1, so 3 + 4 = 8", False), ("tan 60° = 30/h", None), ("OA is perpendicular to PA", None), ("", None),
])
def test_recalculating_a_line(text, expected):
    assert check_line(text)[0] is expected


@pytest.mark.parametrize("text", ["9^9^9^9", "1/0", "tan 90", "(" * 400, "__import__('os')", "sqrt(0-4)", "x"])
def test_calculator_refuses_bad_input(text):
    with pytest.raises(NotNumeric):
        evaluate(text)


@pytest.mark.parametrize("question,solution", [
    ("1. x + 2y + 1 = 0\n2x - 3y - 12 = 0", {"x": 3, "y": -2}), ("Solve x + y = 14 and x - y = 4", {"x": 9, "y": 5}),
    ("x + 2y = 3; 2x + 4y = 6", None), ("xy = 3 and x + y = 4", None), ("Solve 2(x+3) = 14", None),
])
def test_solves_pairs_itself(question, solution):
    assert solve_pair(question) == (pytest.approx(solution) if solution else None)


def test_every_chapter_has_checked_practice_and_notes():
    for chapter in range(1, 15):
        assert sum(i["target"] == f"C{chapter}" for i in PRACTICE) >= 2
        assert sum(n["chapter"] == chapter for n in LOAD("chapter_notes.json")) >= 2
    lines = [i["check"] for i in PRACTICE] + [c for n in LOAD("chapter_notes.json") for c in n["checks"]]
    assert [line for line in lines if check_line(line)[0] is not True] == []


def test_every_chapter_has_its_own_built_in_hints():
    assert list(CHAPTER_HINTS) == [f"C{i}" for i in range(1, 15)]
    for action in ("visual_explanation", "analogous_example", "prerequisite_review"):
        hints = [template(action, "general", "LINE", chapter) for chapter in range(1, 15)]
        assert len(set(hints)) == 14 and all(h.endswith("?") or "?" in h for h in hints)
        assert not any("{" in h for h in hints)


def test_built_in_hint_fits_the_chapter(monkeypatch):
    session = begin(monkeypatch, "Find the height of the tower.", ["tan 30° = 30/h"], wrong=1, chapter=9, reply="unclear")
    assert "height" in respond(session, "dont know").messages[-1].text


def test_slip_in_a_sum_does_not_get_a_chapter_hint(monkeypatch):
    session = begin(monkeypatch, "Find the volume.", ["22/7 × 7 × 7 × 10 = 1440"], wrong=1, chapter=12, reply="unclear",
                    error_category="arithmetic")
    assert "Sketch the solid" not in respond(session, "dont know").messages[-1].text


ANSWER = {"supported": True, "chapter": 3, "final_answer": "x = 3, y = -2", "error_category": "conceptual",
          "mistake": "Only one term was multiplied.", "idea": "The 2 multiplies both terms.",
          "corrected_line": "-2 - 4y - 3y - 12 = 0", "values": [], "finished": False}
PAIR = ["x = -1 - 2y", "2(-1 - 2y) - 3y - 12 = 0", "-2 - 2y - 3y - 12 = 0"]


def begin(monkeypatch, question, steps, wrong=None, reply=None, then=(), working=None, **changes):
    """then: the AI's answers when the working is checked again after a fix."""
    monkeypatch.setenv("GROQ_API_KEY", "test")
    answer = ANSWER | changes | {"lines": [
        {"line": i, "verdict": "incorrect" if i == wrong else "correct"} for i in range(1, len(steps) + 1)]}

    seen = []

    def fake(system, text, schema, **options):
        fields = schema["properties"]
        if "lines" in fields:
            seen.append(text)
            return answer if len(seen) == 1 else answer | {"lines": [], "finished": True} | then[len(seen) - 2]
        if "steps" in fields:
            if working is None:
                raise llm.LLMUnavailable("busy")
            return {"steps": [{"line": line, "why": "why"} for line in working], "sure": True}
        if "verdict" in fields:
            return {"verdict": reply, "evidence": "quoted", "mistake": "m", "idea": "i"}
        raise llm.LLMUnavailable("use the built-in message")

    monkeypatch.setattr(llm, "generate_json", fake)
    return start(ExtractedProblem(question_text=question, student_steps=[
        MathStep(step_number=i, expression=s) for i, s in enumerate(steps, 1)]))


def test_confidence_is_high_when_both_checks_agree(monkeypatch):
    session = begin(monkeypatch, "x + 2y + 1 = 0; 2x - 3y - 12 = 0", PAIR, wrong=3)
    assert (session.diagnosis.first_suspected_step, session.diagnosis.confidence) == (3, 0.85)
    assert session.state.mastery["C3"] < session.state.prior["C3"]


def test_calculation_catches_what_the_ai_missed(monkeypatch):
    session = begin(monkeypatch, "x + 2y + 1 = 0; 2x - 3y - 12 = 0", PAIR, wrong=None)
    assert session.diagnosis.first_suspected_step == 3
    assert session.key.corrected_line == ""


def test_asks_when_the_ai_flags_a_line_whose_numbers_agree(monkeypatch):
    session = begin(monkeypatch, "Find the area of the circle.", ["A = 22/7 × 49 = 154"], wrong=1, chapter=11,
                    error_category="arithmetic")
    assert session.diagnosis.requires_clarification
    assert session.state.mastery == session.state.prior


def test_line_starting_with_equals_is_checked_against_the_one_above(monkeypatch):
    session = begin(monkeypatch, "Find the volume.", ["V = 22/7 × 7 × 7 × 10", "= 1440 cm³"], wrong=None, chapter=12)
    assert session.diagnosis.first_suspected_step == 2


def test_right_sums_do_not_lower_confidence_in_a_wrong_method(monkeypatch):
    session = begin(monkeypatch, "Find the LCM of 12 and 18.", ["LCM = 2 × 3 = 6"], wrong=1, chapter=1)
    assert session.diagnosis.confidence == 0.6


def test_proof_is_never_claimed_with_high_confidence(monkeypatch):
    session = begin(monkeypatch, "Prove that √2 is irrational.", ["Let √2 = a/b"], wrong=1, chapter=1)
    assert session.diagnosis.confidence == 0.6


def test_correct_work_moves_to_a_question_from_the_same_chapter(monkeypatch):
    session = begin(monkeypatch, "Find the mean.", ["Sum = 360", "Mean = 360/20 = 18"], chapter=13, finished=True,
                    reply="finished")
    assert session.phase == "transfer" and session.used_items == ["P13-1"]
    assert respond(session, "16").phase == "complete"


def test_wrong_sums_in_a_reply_are_caught_without_the_ai(monkeypatch):
    session = begin(monkeypatch, "Find the mean.", ["Mean = 360/3 = 120"], wrong=1, chapter=13, reply="finished")
    session = respond(session, "Mean = 360/20 = 19")
    assert session.phase == "tutoring" and "numbers don't agree" in session.state.intervention_history[0].outcome


def test_correct_reply_with_two_statements_is_not_called_wrong(monkeypatch):
    session = begin(monkeypatch, "Find the height of the tower.", ["tan 30° = 30/h"], wrong=1, chapter=9,
                    values=[{"letter": "h", "value": 17.32}], reply="finished")
    session = respond(session, "tan 30 = h/30 so h = 30/√3 = 10√3")
    assert session.phase == "transfer" and session.original_corrected


def test_a_line_confirmed_by_calculation_does_not_need_the_ai(monkeypatch):
    session = begin(monkeypatch, "x + 2y + 1 = 0; 2x - 3y - 12 = 0", PAIR, wrong=3, reply="confirms_error", then=[{}])
    assert respond(session, "-2 - 4y - 3y - 12 = 0").phase == "transfer"


def test_a_fix_is_recognised_after_another_wrong_reply(monkeypatch):
    session = begin(monkeypatch, "Solve by substitution.", PAIR, wrong=3, reply="new_error", then=[{}])
    session = respond(session, "the 2 only goes with the -1")
    assert respond(session, "-2 - 4y - 3y - 12 = 0").phase == "transfer"


def test_chapter_hints_never_come_from_the_smaller_model(monkeypatch):
    calls = []
    session = begin(monkeypatch, "Find the mean.", ["Mean = 360/3 = 120"], wrong=1, chapter=13, reply="unclear")
    answer = llm.generate_json
    monkeypatch.setattr(llm, "generate_json", lambda s, t, schema, **o: calls.append((schema, o)) or answer(s, t, schema))
    respond(session, "no idea")
    hint = next(o for schema, o in calls if "message" in schema["properties"])
    assert hint["wording"] is False and hint["fallback"] is False


def test_copying_a_true_line_is_not_progress(monkeypatch):
    session = begin(monkeypatch, "x + 2y + 1 = 0; 2x - 3y - 12 = 0", PAIR, wrong=3, reply="unclear")
    assert respond(session, "x + 2y + 1 = 0").phase == "tutoring"


TRIG = ["Multiply 1/√2 on both sides", "sin x × 1/√2 + cos x × 1/√2 = 3/4√2 = 3√2/8", "sin(x + 45°) = 3√2/8",
        "x = sin^-1(3√2/8) - 45°"]


def test_loosely_typed_fraction_is_not_called_wrong(monkeypatch):
    session = begin(monkeypatch, "If sin x + cos x = 3/4, show your method.", TRIG, wrong=None, chapter=8, finished=True)
    assert session.diagnosis.rule == "none" and session.checks[1].status == "valid"


def test_lines_after_a_fix_are_checked_before_a_new_question(monkeypatch):
    fix = "sin x/sqrt(2) + cos x/sqrt(2) = 3*sqrt(2)/8"
    rows = lambda **bad: [{"line": i, "verdict": bad.get(f"l{i}", "correct")} for i in range(1, 5)]
    session = begin(monkeypatch, "If sin x + cos x = 3/4, show your method.", TRIG, wrong=2, chapter=8, reply="corrected",
                    then=[{"lines": rows(l2="incorrect", l3="incorrect")}, {"lines": rows()}])
    session = respond(session, fix)
    assert session.phase == "tutoring" and not session.used_items
    assert [c.status for c in session.checks] == ["valid", "valid", "invalid", "not_assessed"]
    assert session.checks[1].expression == fix and session.working_line == TRIG[2]
    session = respond(session, "sin(x + 45°) = 3√2/8")
    assert session.phase == "transfer" and "rest of your working is right" in session.messages[-1].text
    assert {c.status for c in session.checks} == {"valid"}


def test_last_step_of_unfinished_work_can_finish_it(monkeypatch):
    session = begin(monkeypatch, "x + 2y + 1 = 0; 2x - 3y - 12 = 0", PAIR[:2], reply="finished")
    assert session.diagnosis.error_category == "incomplete_reasoning"
    assert "right so far" in session.messages[-1].text
    assert respond(session, "y = -2, x = 3").phase == "transfer"


@pytest.mark.parametrize("question", [
    "sin x + cos x = 3/4", "Solve sin x + cos x = 3/4 for x", "Find the general solution of cos 2x = cos x", "Evaluate sin^-1(1/2)", "Find dy/dx when y = x^2", "Find log 100"])
def test_questions_beyond_class_10_are_refused(question):
    with pytest.raises(BeyondClass10):
        check_scope(question)


@pytest.mark.parametrize("question", [
    "sin A = 3/4", "If sin θ + cos θ = √3, prove that tan θ + cot θ = 1", "Solve tan 2A = cot(A - 18°)", "Solve 2 sin x = 1",
    "Prove that sin^2 A + cos^2 A = 1"])
def test_class_10_trigonometry_is_allowed(question):
    check_scope(question)


def test_every_practice_question_and_case_is_in_scope():
    for item in PRACTICE + list(LOAD("chapter_cases.json")):
        check_scope(item["question"])


def test_inverse_ratios_are_calculated():
    assert check_line("sin^−1(1/2) = 30°")[0] is True
    assert check_line("x = sin⁻¹(3√2/8) − 45^° = -12.97")[0] is True
    assert check_line("tan^-1(1) = 60")[0] is False


def unsure(monkeypatch, reply, then=({"lines": [{"line": 2, "verdict": "correct"}]},)):
    return begin(monkeypatch, "Prove that √2 is irrational.", ["Let √2 = a/b", "So 2b² = a²"], wrong=1, chapter=1,
                 weaker_model=True, reply=reply, then=list(then))


def test_smaller_model_alone_never_calls_a_line_wrong(monkeypatch):
    session = unsure(monkeypatch, "unclear")
    assert session.checks[0].status == "unread" and "It may be right" in session.messages[-1].text
    assert session.state.mastery == session.state.prior
    respond(session, "dont know")
    assert session.phase == "transfer" and "won't count it as a mistake" in session.messages[-1].text
    assert [c.status for c in session.checks] == ["not_assessed"] * 2 and "try this question again later" in session.messages[-1].text
    assert session.checks[0].expression == "Let √2 = a/b" and not session.original_corrected


def test_explaining_an_uncertain_line_settles_it(monkeypatch):
    session = respond(unsure(monkeypatch, "understands"), "every rational number can be written like that")
    assert session.checks[0].status == "valid" and session.original_corrected


def stuck(monkeypatch, working):
    session = begin(monkeypatch, "Find the mean.", ["Mean = 360/3 = 120"], wrong=1, chapter=13, reply="unclear", working=working)
    return respond(respond(session, "dont know"), "pls tell the answer with the working")


def test_chapter_working_is_shown_after_two_hints(monkeypatch):
    session = stuck(monkeypatch, ["Mean = 360/20 = 18"])
    assert "360/20 = 18" in session.messages[-2].text and session.phase == "transfer"


@pytest.mark.parametrize("working", [None, ["Mean = 360/20 = 19"]])
def test_working_that_cannot_be_confirmed_is_not_shown(monkeypatch, working):
    session = stuck(monkeypatch, working)
    assert session.phase == "tutoring" and "working I'm sure of" in session.messages[-1].text


def test_plain_algebra_still_uses_the_exact_checker(monkeypatch):
    session = begin(monkeypatch, "Solve 2(x + 3) = 14", ["2x + 3 = 14"], wrong=None)
    assert session.mode == "algebra" and session.diagnosis.rule == "partial_distribution"


@pytest.mark.parametrize("text,leaks", [
    ("It should read PT² = 100 − 36.", True), ("The tangent is 8 cm long, so PT = 8.", True), ("So PT^2 = 64.", True),
    ("Where is the right angle in this triangle?", False), ("You used 100 + 36. Which side is the longest?", False),
])
def test_key_guard(text, leaks):
    key = AnswerKey(chapter=10, corrected_line="PT^2 = 100 - 36 = 64", final_answer="8 cm")
    assert reveals_key(text, key, "P is 10 cm from O. PT^2 = 100 + 36") is leaks


@pytest.mark.parametrize("reply_text", ["x/2 + y = 0.8", "(x/2) + y = 0.8"])
def test_fixing_a_miscopied_line_is_accepted_at_once(monkeypatch, reply_text):
    session = begin(monkeypatch, "If x/2 + y = 0.8 and 7/(x + y/2) = 10, find x + y.", ["x + y = 0.8"], wrong=1,
                    reply="understands", then=[{}], corrected_line="x/2 + y = 0.8", final_answer="1")
    session = respond(session, reply_text)
    assert session.phase == "transfer" and session.original_corrected


def test_repeating_the_wrong_line_is_not_a_fix(monkeypatch):
    session = begin(monkeypatch, "If x/2 + y = 0.8 and 7/(x + y/2) = 10, find x + y.", ["x + y = 0.8"], wrong=1,
                    reply="unclear", corrected_line="x/2 + y = 0.8", final_answer="1")
    assert respond(session, "x + y = 0.8").phase == "tutoring"
