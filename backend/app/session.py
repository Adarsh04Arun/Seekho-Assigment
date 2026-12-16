"""The tutoring loop: diagnose, choose, teach, read the reply, update, repeat."""
from .diagnosis.cognitive_model import new_state, observe
from .diagnosis.misconception import diagnose
from .diagnosis.skill_map import DEFAULT_PRIOR, ITEMS, SCENARIOS, transfer_item
from .mathematics.verifier import verify
from .schemas import (ExtractedProblem, InterventionRecord, MathStep, Message, Session, StateChange,
                      TutoringAction)
from .tutoring.policy import choose_intervention
from .tutoring.replies import ReplyReading, read_reply
from .tutoring.tutor import tutor_message


def _observe(session: Session, skills, correct, weight, note, hinted=False) -> None:
    before = dict(session.state.mastery)
    observe(session.state, skills, correct, weight, note, hinted)
    session.changes.append(StateChange(turn=len(session.changes) + 1, trigger=note[:500], before=before,
                                       after=dict(session.state.mastery)))


def _teach(session: Session, use_llm: bool, student_line: str | None = None) -> None:
    """Pick the next intervention and say it."""
    action = choose_intervention(session.state, session.diagnosis)
    session.action = action
    session.state.current_concept = action.target_skill
    session.state.intervention_history.append(InterventionRecord(
        action=action.action, target_skill=action.target_skill, reason=action.reason))
    if action.action == "human_support":
        session.phase = "handed_over"
    else:
        session.state.hint_count += 1
    session.messages.append(tutor_message(action, session.diagnosis, session.current_question,
                                          session.working_line, student_line, session.messages, use_llm))


def _practise(session: Session, text: str, reason: str) -> None:
    target = session.state.current_concept or "S5"
    session.action = TutoringAction(action="independent_practice", reason=reason, target_skill=target)
    session.state.intervention_history.append(InterventionRecord(
        action="independent_practice", target_skill=target, reason=reason))
    session.messages.append(Message(role="tutor", text=text, source="template", action="independent_practice"))


def _offer_transfer(session: Session, opening: str, reason: str) -> None:
    item = transfer_item(session.state.current_concept or "S5", session.used_items, session.current_question)
    if item is None:
        session.phase = "complete"
        _practise(session, f"{opening} You have used all the practice questions for this skill.",
                  "No unused question is left for this skill.")
        return
    session.used_items.append(item["id"])
    session.current_question = session.working_line = item["expression"]
    session.phase = "transfer"
    verb = "Solve" if "=" in item["expression"] else "Expand"
    _practise(session, f"{opening} Now try a new one without a hint. {verb} {item['expression']} "
              "and show each line.", reason)


def start(problem: ExtractedProblem, prior: dict[str, float] | None = None,
          scenario_id: str | None = None) -> Session:
    """Raises UnsupportedMath if the question cannot be read."""
    result = verify(problem.question_expression, problem.student_steps)
    diagnosis = diagnose(result)
    session = Session(
        scenario_id=scenario_id, problem=problem, current_question=problem.question_expression,
        working_line=result.before.text, phase="tutoring", checks=result.checks, diagnosis=diagnosis,
        state=new_state(prior or dict(DEFAULT_PRIOR)),
        action=TutoringAction(action="socratic_question", reason="Starting", target_skill="S5"), messages=[])

    if diagnosis.rule == "none":
        # A right answer alone is weak evidence, so ask for transfer before trusting it.
        if result.before.kind == "expression":
            target = "S6"
        else:
            target = "S2" if "(" in problem.question_expression else "S5"
        session.state.current_concept = target
        session.original_corrected = True
        shown = sum(c.status == "valid" for c in result.checks) > 1
        _observe(session, [target], True, 0.6 if shown else 0.3,
                 "Correct solution with working" if shown else "Correct answer with little working shown")
        _offer_transfer(session, "Your solution is correct." if shown else
                        "That answer is correct, but I can't see how you got it.",
                        "The solution is correct, so check that the method carries over.")
        return session

    if diagnosis.rule not in ("incomplete", "unknown"):
        _observe(session, diagnosis.affected_skills, False, diagnosis.confidence,
                 f"{diagnosis.title} (line {diagnosis.first_suspected_step})")
    _teach(session, scenario_id is None, result.after.text if result.after else None)
    return session


def start_scenario(scenario_id: str) -> Session:
    scenario = next(s for s in SCENARIOS if s["id"] == scenario_id)
    return start(ExtractedProblem(
        question_text=f"Solve {scenario['question']}", question_expression=scenario["question"],
        student_steps=[MathStep(step_number=i, expression=s) for i, s in enumerate(scenario["steps"], 1)]),
        prior=scenario["prior"], scenario_id=scenario_id)


def respond(session: Session, reply: str) -> Session:
    if session.phase not in ("tutoring", "transfer"):
        raise ValueError("This session has finished")
    simulated = session.scenario_id is not None  # demos never call the LLM, so they are repeatable
    last_tutor = next((m.text for m in reversed(session.messages) if m.role == "tutor"), "")
    session.messages.append(Message(role="student", text=reply, source="simulated" if simulated else "student"))
    reading = read_reply(reply, session.working_line, session.diagnosis.rule, last_tutor, not simulated)
    if history := session.state.intervention_history:
        history[-1].outcome = f"{reading.evidence} ({reading.evaluator})"[:500]

    if session.phase == "transfer":
        _after_transfer(session, reading, not simulated)
    else:
        _after_hint(session, reading, not simulated)
    return session


def _after_transfer(session: Session, reading: ReplyReading, use_llm: bool) -> None:
    item = next(i for i in ITEMS if i["id"] == session.used_items[-1])
    if reading.kind == "correct":
        skills = item["skills"] if reading.finished else [item["target"]]
        _observe(session, skills, True, 1.0, f"New question, no hint: {reading.evidence}")
        session.transfer_results.append(True)
        session.state.repeated_error_count = 0
        session.phase = "complete"
        _practise(session, "That's right, and you did it without a hint. The same idea worked on a new question.",
                  "The idea carried over to a new question.")
    elif reading.kind == "error":
        session.transfer_results.append(False)
        _wrong_line(session, reading, use_llm)
    else:
        _practise(session, f"Show me your working for {session.working_line}. Even one line helps.",
                  "The new question needs written working before it can be checked.")


def _wrong_line(session: Session, reading: ReplyReading, use_llm: bool) -> None:
    same = reading.diagnosis.rule == session.diagnosis.rule
    session.state.repeated_error_count = session.state.repeated_error_count + 1 if same else 0
    session.diagnosis = reading.diagnosis
    if reading.diagnosis.rule != "unknown":
        _observe(session, reading.diagnosis.affected_skills, False, reading.diagnosis.confidence, reading.evidence)
    session.phase = "tutoring"
    _teach(session, use_llm)


def _after_hint(session: Session, reading: ReplyReading, use_llm: bool) -> None:
    rule, skills = session.diagnosis.rule, session.diagnosis.affected_skills
    if reading.kind == "correct":
        _observe(session, skills, True, 1.0, f"After a hint: {reading.evidence}", hinted=True)
        session.state.repeated_error_count = 0
        if rule == "incomplete" and not reading.finished:
            session.working_line = reading.last_correct
            _practise(session, f"Yes, {session.working_line} is correct. Keep going to the final answer.",
                      "The new line is correct and the solution still needs finishing.")
            return
        if not session.transfer_results:
            session.original_corrected = True
        _offer_transfer(session, "Yes, that line is correct now.",
                        "The line was corrected with help, so check it on a new question without help.")
    elif reading.kind == "error":
        _wrong_line(session, reading, use_llm)
    elif reading.kind == "understands":
        session.explained_concept = True
        _observe(session, skills, True, 0.5, reading.evidence, hinted=True)
        _practise(session, f"Good, use that idea. Rewrite the line that comes after {session.working_line}.",
                  "The explanation sounds right, so let the student apply it.")
    else:
        if reading.kind == "confirms_error" and rule not in ("incomplete", "unknown"):
            session.state.repeated_error_count += 1
            _observe(session, skills, False, 0.6, reading.evidence)
        # "I don't know" is not evidence of a misconception: change approach, keep the estimate.
        _teach(session, use_llm)
