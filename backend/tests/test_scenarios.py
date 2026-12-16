from app.diagnosis.skill_map import SCENARIOS
from app.session import start_scenario
from tests.helpers import begin, play

A, B = SCENARIOS


def actions(session):
    return [r.action for r in session.state.intervention_history]


def test_both_students_start_the_same_way():
    a, b = start_scenario("student-a"), start_scenario("student-b")
    assert a.diagnosis == b.diagnosis
    assert a.messages[0].text == b.messages[0].text


def test_student_a_corrects_and_transfers():
    session = play(start_scenario("student-a"), *A["replies"])
    assert session.phase == "complete"
    assert session.explained_concept and session.original_corrected
    assert session.transfer_results == [True]
    assert session.state.hint_count == 1


def test_student_b_gets_different_strategies():
    session = play(start_scenario("student-b"), *B["replies"][:2])
    assert actions(session) == ["socratic_question", "visual_explanation", "prerequisite_review"]
    assert session.messages[2].area_model.terms == ["x", "3"]


def test_failed_transfer_is_not_mastery():
    session = play(start_scenario("student-b"), *B["replies"])
    assert session.original_corrected
    assert session.transfer_results == [False]
    assert session.phase == "tutoring"
    assert session.action.action == "analogous_example"
    assert session.state.mastery["S2"] < 0.5


def test_prerequisite_estimate_changes_the_path():
    strong = begin("2(x+3)=14", "2x+3=14")  # default prior for multiplication is high
    play(strong, "only the x", "only the x")
    assert actions(strong)[-1] == "analogous_example"


def test_confusion_changes_approach_but_not_the_estimate():
    session = begin("2(x+3)=14", "2x+3=14")
    before = dict(session.state.mastery)
    play(session, "I don't know")
    assert session.action.action == "visual_explanation"
    assert session.state.mastery == before


def test_shows_the_working_when_hints_run_out():
    session = play(begin("2(x+3)=14", "2x+3=14"), *["no idea"] * 4)
    shown = next(m.text for m in session.messages if m.action == "worked_solution")
    assert "2x = 8" in shown and "x = 4" in shown
    assert session.phase == "transfer" and not session.original_corrected


def test_working_is_shown_on_request_only_after_two_hints():
    session = play(begin("2(x+3)=14", "2x+3=14"), "pls tell the answer with the working")
    assert session.phase == "tutoring" and "x = 4" not in session.messages[-1].text
    play(session, "can u pls tell the answer with the working")
    assert session.phase == "transfer" and "x = 4" in session.messages[-2].text


def test_answer_without_working_is_not_trusted():
    session = begin("2(x+3)=14", "x=4")
    assert session.phase == "transfer"
    assert "can't see how" in session.messages[-1].text


def test_unfinished_work_continues_to_the_end():
    session = begin("2(x+3)=14", "2x+6=14")
    play(session, "2x = 8")
    assert session.phase == "tutoring" and session.working_line == "2x = 8"
    play(session, "x = 4")
    assert session.phase == "transfer"


def test_half_an_equation_is_understood():
    session = play(begin("2(x+3)=14", "2x+3=14"), "it should be 2x + 6")
    assert session.checks[0].status == "valid" and "Keep going" in session.messages[-1].text


def test_rest_of_the_working_is_checked_after_a_fix():
    session = begin("2(x+3)=14", "2x+3=14", "2x=11", "x=5.5")
    play(session, "2x+6=14")
    assert session.phase == "tutoring" and "2x=11 from the old line" in session.messages[-1].text
    assert [c.status for c in session.checks[:2]] == ["valid", "invalid"]
    assert session.checks[2].status == "follows"
    play(session, "2x=8")
    assert "x=5.5 from the old line" in session.messages[-1].text
    assert sum(not e.correct for e in session.state.evidence) == 1  # carried lines are not new mistakes
    assert play(session, "x=4").phase == "transfer" and session.original_corrected


def test_second_separate_mistake_is_found_after_the_first_is_fixed():
    session = play(begin("2(x+3)=14", "2x+3=14", "2x=8", "x=6"), "2x+6=14")
    assert session.phase == "tutoring" and session.diagnosis.first_suspected_step == 3
    assert session.action.action in ("small_hint", "socratic_question")  # help starts again for a new line


def test_copying_the_question_is_not_progress():
    session = play(begin("2(x+3)=14", "2x+3=14"), "2(x + 3) = 14")
    assert session.phase == "tutoring" and not session.original_corrected


def test_side_arithmetic_is_ignored():
    session = play(begin("2(x+3)=14", "2x+3=14"), "3 * 10 + 2 = 32, I don't get it")
    assert session.diagnosis.rule == "partial_distribution"
