"""The tutoring loop: diagnose, choose, teach, read the reply, update, repeat."""
import re

from . import general, llm
from .diagnosis.cognitive_model import new_state, observe
from .diagnosis.misconception import diagnose
from .diagnosis.skill_map import DEFAULT_PRIOR, ITEMS, PRACTICE, SCENARIOS, transfer_item
from .mathematics.parser import UnsupportedMath
from .mathematics.verifier import verify
from .scope import check_scope
from .schemas import (AnswerKey, ExtractedProblem, InterventionRecord, MathStep, Message, Session, StateChange,
                      StepCheck, TutoringAction)
from .tutoring.policy import choose_intervention
from .tutoring.replies import ReplyReading, read_reply
from .tutoring.tutor import tutor_message
from .tutoring.worked import algebra as algebra_working


def _observe(session: Session, skills, correct, weight, note, hinted=False) -> None:
    before = dict(session.state.mastery)
    observe(session.state, skills, correct, weight, note, hinted)
    session.changes.append(StateChange(turn=len(session.changes) + 1, trigger=note[:500], before=before,
                                       after=dict(session.state.mastery)))


def _teach(session: Session, use_llm: bool, student_line: str | None = None) -> None:
    """Pick the next intervention and say it."""
    action = choose_intervention(session.state, session.diagnosis)
    if action.action == "human_support" and not session.scenario_id:
        return _show_working(session, "The hints did not help, so show the working.")
    session.action = action
    session.state.current_concept = action.target_skill
    session.state.intervention_history.append(InterventionRecord(
        action=action.action, target_skill=action.target_skill, reason=action.reason))
    if action.action == "human_support":
        session.phase = "handed_over"
    else:
        session.state.hint_count += 1
    session.messages.append(tutor_message(action, session.diagnosis, session.current_question,
                                          session.working_line, student_line, session.messages, use_llm,
                                          session.key))


ASKS_FOR_ANSWER = re.compile(
    r"\b(tell|show|give|explain|need|want|see)\b.{0,40}\b(answer|solution|working|steps?)\b|\bsolve (it|this) for me\b", re.I)


def _hints_tried(session: Session) -> int:
    """On the student's own question every hint counts. On a practice question, only those since it was set."""
    return sum((not session.used_items or not r.resolved) and r.action not in ("independent_practice", "worked_solution", "human_support")
               for r in session.state.intervention_history)


def _show_working(session: Session, reason: str) -> None:
    """Explain the whole question, then check understanding on a similar one."""
    target = session.state.current_concept or "S5"
    try:
        lines = general.explain(session) if session.mode == "general" else algebra_working(session.current_question)
    except (llm.LLMUnavailable, KeyError, TypeError):
        session.action = TutoringAction(action="human_support", target_skill=target,
                                        reason=f"{reason} The working could not be prepared reliably.")
        session.state.intervention_history.append(InterventionRecord(
            action="human_support", target_skill=target, reason=session.action.reason))
        session.messages.append(Message(role="tutor", source="template", action="human_support", text=(
            "I can't show you working I'm sure of right now. Ask me for the answer again in a little while, or show "
            "this page to your teacher.")))
        return
    for record in session.state.intervention_history:
        record.resolved = True
    session.state.intervention_history.append(InterventionRecord(
        action="worked_solution", target_skill=target, reason=reason, resolved=True))
    session.messages.append(Message(
        role="tutor", source="llm" if session.mode == "general" else "template", action="worked_solution",
        text="\n".join(["Let's go through it together.", *lines])[:2000]))
    _offer_transfer(session, "Compare that with your own working.",
                    f"{reason} Seeing it is not the same as learning it, so a similar question comes next.")


def _practise(session: Session, text: str, reason: str) -> None:
    target = session.state.current_concept or "S5"
    session.action = TutoringAction(action="independent_practice", reason=reason, target_skill=target)
    session.state.intervention_history.append(InterventionRecord(
        action="independent_practice", target_skill=target, reason=reason))
    session.messages.append(Message(role="tutor", text=text, source="template", action="independent_practice"))


def _offer_transfer(session: Session, opening: str, reason: str) -> None:
    if session.mode == "general":
        return _offer_chapter_question(session, opening, reason)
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


def _offer_chapter_question(session: Session, opening: str, reason: str) -> None:
    chapter = f"C{session.key.chapter}"
    item = next((i for i in PRACTICE if i["target"] == chapter and i["id"] not in session.used_items), None)
    if item is None:
        session.phase = "complete"
        _practise(session, f"{opening} You have used all the practice questions for this chapter.",
                  "No unused question is left for this chapter.")
        return
    session.used_items.append(item["id"])
    session.current_question = session.working_line = item["question"]
    session.key = AnswerKey(chapter=session.key.chapter, final_answer=item["answer"])
    session.phase = "transfer"
    _practise(session, f"{opening} Now try a new one without a hint. {item['question']} Show each line.", reason)


def start(problem: ExtractedProblem, prior: dict[str, float] | None = None,
          scenario_id: str | None = None) -> Session:
    """Use the exact algebra checker when it can read the work, and the general one otherwise."""
    check_scope(problem.question_text or problem.question_expression)
    problem = problem.model_copy(deep=True)
    source = problem.question_expression or problem.question_text
    expression = re.sub(r"^\s*(solve|simplify|expand)\b( for [a-z])?[\s:]*", "", source, flags=re.I).strip(" .")
    exact: UnsupportedMath | None = None
    try:
        result = verify(expression, problem.student_steps)
    except UnsupportedMath as error:
        exact = error
    else:
        first_unread = next((c.step_number for c in result.checks if c.status == "unread"), None)
        settled = result.first_invalid and (not first_unread or result.first_invalid < first_unread)
        if first_unread is None or settled or not llm.configured():
            problem.question_expression = expression
            return _start_algebra(problem, prior, scenario_id)
    if not llm.configured():
        raise exact
    return _start_general(problem)


def _start_general(problem: ExtractedProblem) -> Session:
    key, checks, diagnosis = general.check(problem)
    question = problem.question_text.strip() or problem.question_expression
    chapter = f"C{key.chapter}"
    session = Session(
        mode="general", key=key, problem=problem, current_question=question, working_line=_line_to_discuss(checks, question),
        phase="tutoring", checks=checks, diagnosis=diagnosis, state=new_state(dict(DEFAULT_PRIOR)),
        action=TutoringAction(action="socratic_question", reason="Starting", target_skill=chapter), messages=[])
    session.state.current_concept = chapter
    if diagnosis.rule == "none":
        session.original_corrected = True
        shown = len(checks) > 1
        _observe(session, [chapter], True, 0.5 if shown else 0.25, "No error found in the working" if shown
                 else "Correct answer with little working shown")
        _offer_transfer(session, "I found no mistakes in your solution." if shown else
                        "That answer looks right, but I can't see how you got it.",
                        "No mistake was found, so check that the method carries over.")
        return session
    _record_mistake(session)
    _teach(session, True)
    return session


def _line_to_discuss(checks: list[StepCheck], question: str) -> str:
    stuck = next((c for c in checks if c.status in ("invalid", "unread")), checks[-1] if checks else None)
    return stuck.expression if stuck else question


def _record_mistake(session: Session) -> None:
    diagnosis = session.diagnosis
    if session.mode == "algebra":
        if diagnosis.rule not in ("incomplete", "unknown"):
            _observe(session, diagnosis.affected_skills, False, diagnosis.confidence,
                     f"{diagnosis.title} (line {diagnosis.first_suspected_step})")
    elif diagnosis.error_category not in ("unknown", "incomplete_reasoning") and not diagnosis.requires_clarification:
        _observe(session, diagnosis.affected_skills, False, diagnosis.confidence,
                 f"Possible mistake on line {diagnosis.first_suspected_step}")


def _pending(session: Session) -> int | None:
    """Position of the line of the student's own working that is still being discussed."""
    if session.used_items or session.scenario_id:  # on a practice question, or in a scripted demo
        return None
    open_lines = ("invalid", "unread") if session.mode == "general" else ("invalid",)
    return next((i for i, c in enumerate(session.checks) if c.status in open_lines), None)


def _fixed_lines(session: Session, reading: ReplyReading, reply: str, fallback: str) -> list[str]:
    if session.mode == "algebra":
        return [(reading.last_correct or reply_line(reading.evidence))[:200]]
    return [row.strip()[:200] for row in re.split(r"[;\n]", reply) if "=" in row] or [fallback[:200]]


def _keep_going(session: Session) -> None:
    if session.mode == "general":
        session.key.mistake, session.key.idea = "The working is correct so far but not finished.", ""
        session.diagnosis = general.unfinished(session.key)
    _practise(session, f"Yes, {session.working_line} is correct. Keep going to the final answer.",
              "The new line is correct and the solution still needs finishing.")


def _carry_on(session: Session, reading: ReplyReading, reply: str, at: int, use_llm: bool) -> None:
    lead, note = "Yes, that line is correct now.", "You worked this out with help"
    """Put the fixed line into the student's working, then check the lines after it."""
    old = session.checks
    unsure = old[at].status == "unread"
    if unsure and reading.kind != "correct":
        reply = ""  # keep the line as it was written
    confirmed = not unsure or reading.kind in ("correct", "understands")
    if unsure:
        lead, note = (("Thanks, that makes sense.", "You explained this line") if confirmed else
                      (f"I can't confirm {old[at].expression} myself, so I won't count it as a mistake. Check it with "
                       "your teacher.", "Not confirmed. Ask your teacher about this line"))
    fixed = _fixed_lines(session, reading, reply,
                         old[at].expression if old[at].status == "unread" else " ".join(reply.split()))[:20 - at]
    # A reply that reaches the answer replaces everything after the mistake.
    later = [] if reading.finished else old[at + 1:][:20 - at - len(fixed)]
    lines = [c.expression for c in old[:at]] + fixed + [c.expression for c in later]
    session.problem.student_steps = [MathStep(step_number=i, expression=t) for i, t in enumerate(lines, 1)]
    accepted = at + len(fixed)
    settled = old[:at] + [StepCheck(step_number=at + i, expression=t, note=note,
                                   status="valid" if confirmed else "not_assessed")
                          for i, t in enumerate(fixed, 1)]
    for record in session.state.intervention_history:
        record.resolved = True

    if reading.finished:
        session.checks = settled
        session.original_corrected = True
        return _offer_transfer(session, "Yes, that gets you to the right answer.",
                               "The question was finished with help, so check it on a new question without help.")

    if not confirmed and session.key.weaker_model:
        # Asking about every line in turn would not help, because the same model would judge them.
        session.checks = settled + [c.model_copy(update={"status": "not_assessed", "note": "Not checked"}) for c in later]
        rest = " I haven't checked the lines after it, so try this question again later for a full check." if later else ""
        return _offer_transfer(session, f"{lead}{rest}", "This line could not be confirmed, so move on without counting it.")

    if session.mode == "general":
        session.key, checks, session.diagnosis = general.check(session.problem, accepted)
        session.checks = settled + checks[accepted:]
        session.working_line = _line_to_discuss(session.checks, session.current_question)
        student_line = None
    else:
        result = verify(session.problem.question_expression, session.problem.student_steps)
        session.diagnosis = diagnose(result)
        session.checks = settled + result.checks[accepted:]
        session.working_line = result.before.text
        student_line = result.after.text if result.after else None

    for now, before in zip(session.checks[accepted:], later):
        if now.status == "not_assessed" and before.status == "follows":
            now.status, now.note = "follows", before.note

    if session.diagnosis.rule == "none":
        sure = all(c.status == "valid" for c in session.checks)
        session.original_corrected = sure
        rest = " The rest of your working is right too." if later and sure else (
            "" if sure else " I found nothing wrong in the other lines.")
        return _offer_transfer(session, f"{lead}{rest}",
                               "No mistake is left to work on, so check it on a new question without help.")

    if session.diagnosis.rule == "incomplete" or session.diagnosis.error_category == "incomplete_reasoning" and (
            session.diagnosis.first_suspected_step is None):
        return _keep_going(session)
    wrong = session.diagnosis.first_suspected_step
    before = old[at + wrong - accepted] if wrong and wrong > accepted else None
    if before and before.status == "follows":
        # Sound work built on the old mistake. It needs updating, but it isn't a new error.
        return _practise(session, f"{lead} You worked out {before.expression} from the old "
                         "line, so it needs to change too. What should it say now?",
                         "This line carried the earlier mistake forward, so it isn't counted as a new one.")
    _record_mistake(session)
    _teach(session, use_llm, student_line)
    message = session.messages[-1]
    message.text = f"{lead} {message.text}"[:2000]


def _start_algebra(problem: ExtractedProblem, prior: dict[str, float] | None = None,
          scenario_id: str | None = None) -> Session:
    result = verify(problem.question_expression, problem.student_steps)
    diagnosis = diagnose(result)
    session = Session(
        scenario_id=scenario_id, problem=problem, current_question=problem.question_expression,
        working_line=result.before.text, phase="tutoring", checks=result.checks, diagnosis=diagnosis,
        state=new_state({**DEFAULT_PRIOR, **(prior or {})}),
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

    _record_mistake(session)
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
    if (not simulated and session.phase == "tutoring" and ASKS_FOR_ANSWER.search(reply) and "=" not in reply
            and _hints_tried(session) >= 2):
        session.state.intervention_history[-1].outcome = "Asked for the working"
        _show_working(session, "The student asked for the working after trying several hints.")
        return session
    if session.mode == "general":
        reading = general.read_reply(session, reply, last_tutor)
    else:
        reading = read_reply(reply, session.working_line, session.diagnosis.rule, last_tutor, not simulated)
    if history := session.state.intervention_history:
        history[-1].outcome = f"{reading.evidence} ({reading.evaluator})"[:500]

    if session.phase == "transfer":
        _after_transfer(session, reading, not simulated)
    else:
        _after_hint(session, reading, reply, not simulated)
    return session


def _after_transfer(session: Session, reading: ReplyReading, use_llm: bool) -> None:
    if session.mode == "general":
        target = f"C{session.key.chapter}"
        if reading.kind == "correct" and not reading.finished:
            _practise(session, "That step is right. Carry on to the final answer.",
                      "The new question is not finished yet.")
            return
        item = {"target": target, "skills": [target]}
    else:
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
        _practise(session, f"Show me your working for this question: {session.working_line} Even one line helps.",
                  "The new question needs written working before it can be checked.")


def reply_line(evidence: str) -> str:
    """The student's own words from a reading, without the label added for display."""
    return re.sub(r"^(Wrote|Said:) |, but the numbers don't agree$", "", evidence).strip("\"' ") or "your last line"


def _wrong_line(session: Session, reading: ReplyReading, use_llm: bool) -> None:
    same = reading.diagnosis.rule == session.diagnosis.rule
    session.state.repeated_error_count = session.state.repeated_error_count + 1 if same else 0
    session.diagnosis = reading.diagnosis
    if session.mode == "general":
        session.working_line = reply_line(reading.evidence)
    if reading.diagnosis.error_category != "unknown":
        _observe(session, reading.diagnosis.affected_skills, False, reading.diagnosis.confidence, reading.evidence)
    session.phase = "tutoring"
    _teach(session, use_llm)


def _after_hint(session: Session, reading: ReplyReading, reply: str, use_llm: bool) -> None:
    rule, skills = session.diagnosis.rule, session.diagnosis.affected_skills
    at = _pending(session)
    if at is not None and session.checks[at].status == "unread" and reading.kind != "error":
        return _carry_on(session, reading, reply, at, use_llm)
    if reading.kind == "correct":
        _observe(session, skills, True, 1.0, f"After a hint: {reading.evidence}", hinted=True)
        session.state.repeated_error_count = 0
        if at is not None:
            return _carry_on(session, reading, reply, at, use_llm)
        unfinished = rule == "incomplete" or session.mode == "general" and not session.used_items
        if unfinished and not reading.finished:
            if not session.scenario_id:
                for line in _fixed_lines(session, reading, reply, " ".join(reply.split()))[:20 - len(session.checks)]:
                    step = len(session.checks) + 1
                    session.checks.append(StepCheck(step_number=step, expression=line, status="valid",
                                                    note="You worked this out with help"))
                    session.problem.student_steps.append(MathStep(step_number=step, expression=line))
            session.working_line = reading.last_correct or reply_line(reading.evidence)
            return _keep_going(session)
        if not session.transfer_results:
            session.original_corrected = True
        _offer_transfer(session, "Yes, that line is correct now.",
                        "The line was corrected with help, so check it on a new question without help.")
    elif reading.kind == "error":
        _wrong_line(session, reading, use_llm)
    elif reading.kind == "understands":
        session.explained_concept = True
        _observe(session, skills, True, 0.5, reading.evidence, hinted=True)
        _practise(session, "Good, use that idea. Now rewrite the line we were looking at."
                  if session.mode == "general" else
                  f"Good, use that idea. Rewrite the line that comes after {session.working_line}.",
                  "The explanation sounds right, so let the student apply it.")
    else:
        if reading.kind == "confirms_error" and rule not in ("incomplete", "unknown") and (
                session.diagnosis.error_category not in ("incomplete_reasoning", "unknown") or rule == "lost_solution"):
            session.state.repeated_error_count += 1
            _observe(session, skills, False, 0.6, reading.evidence)
        # "I don't know" is not evidence of a misconception: change approach, keep the estimate.
        _teach(session, use_llm)
