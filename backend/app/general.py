"""Check working from any Class 10 chapter.

The exact algebra checker can't read proofs, geometry or statistics, so here a
language model judges each line. It is not trusted alone: numeric.py recalculates
the numbers, and confidence depends on whether the two agree.
"""
import re

from . import knowledge, llm, prompts
from .diagnosis.misconception import CLARIFY_BELOW
from .diagnosis.skill_map import SKILLS
from .mathematics.numeric import check_line, solve_pair
from .mathematics.parser import normalise
from .scope import BeyondClass10
from .schemas import AnswerKey, Category, ErrorDiagnosis, ExtractedProblem, Session, StepCheck
from .tutoring import guardrails
from .tutoring.replies import ReplyReading

CHAPTERS = "; ".join(f"{i} {SKILLS[f'C{i}']['name']}" for i in range(1, 15))

# Hand-set, not calibrated.
BOTH_AGREE, AI_ONLY, CALCULATION_ONLY, DISAGREE = 0.85, 0.6, 0.75, 0.4

CHECK = prompts.load("check_working", chapters=CHAPTERS)

CATEGORIES = [c for c in Category.__args__]
CHECK_SCHEMA = {"type": "object", "properties": {
    "supported": {"type": "boolean"},
    "beyond_class_10": {"type": "boolean"},
    "chapter": {"type": "integer"},
    "final_answer": {"type": "string"},
    "lines": {"type": "array", "items": {"type": "object", "properties": {
        "line": {"type": "integer"},
        "verdict": {"type": "string", "enum": ["correct", "incorrect", "carried", "unclear"]}}}},
    "error_category": {"type": "string", "enum": CATEGORIES},
    "mistake": {"type": "string"}, "idea": {"type": "string"}, "corrected_line": {"type": "string"},
    "values": {"type": "array", "items": {"type": "object", "properties": {
        "letter": {"type": "string"}, "value": {"type": "number"}}}},
    "finished": {"type": "boolean"}}}

REPLY = prompts.load("judge_reply")
REPLY_SCHEMA = {"type": "object", "properties": {
    "verdict": {"type": "string", "enum": ["finished", "corrected", "understands", "confirms_error", "new_error",
                                           "unclear"]},
    "evidence": {"type": "string"}, "mistake": {"type": "string"}, "idea": {"type": "string"}}}


class NotSupported(ValueError):
    pass


def _joined(lines: list[str]) -> list[str]:
    """Give a line that starts with "=" the value it continues from."""
    joined = []
    for i, line in enumerate(lines):
        if i and line.strip().startswith("=") and "=" in lines[i - 1]:
            line = f"{lines[i - 1].split('=')[-1]} {line.strip()}"
        joined.append(line)
    return joined


def _diagnosis(key: AnswerKey, category: str, confidence: float, evidence: list[str],
               step: int | None = None) -> ErrorDiagnosis:
    chapter = f"C{key.chapter}"
    mistake = "" if guardrails.unsafe_text(key.mistake) else key.mistake
    return ErrorDiagnosis(
        first_suspected_step=step, rule="general", title=mistake[:200] or "A step to look at again",
        error_category=category, affected_skills=["S1", chapter] if category == "arithmetic" else [chapter],
        explanation=mistake or "A line does not seem to follow.", evidence=evidence, confidence=confidence,
        requires_clarification=confidence < CLARIFY_BELOW)


def unfinished(key: AnswerKey) -> ErrorDiagnosis:
    return _diagnosis(key, "incomplete_reasoning", 0.7, ["The AI found no wrong line"])


def check(problem: ExtractedProblem, accepted: int = 0) -> tuple[AnswerKey, list[StepCheck], ErrorDiagnosis]:
    """Raises LLMUnavailable without a working model, NotSupported for other subjects.

    The first `accepted` lines were settled earlier in the session and are not judged again.
    """
    question = problem.question_text.strip() or problem.question_expression
    lines = [s.expression for s in problem.student_steps]
    notes = knowledge.search_text(question, limit=2)
    raw = llm.generate_json(CHECK, "\n".join([
        "Question:", question, "", "Working:", *(f"Line {i}: {t}" for i, t in enumerate(lines, 1)), "",
        *([f"Lines 1 to {accepted} are already accepted as correct. Judge the lines after them.", ""] if accepted else []),
        "Common mistakes in this area, for reference:", *(f"- {n['text']}" for n in notes)]),
        CHECK_SCHEMA, effort="medium", timeout=60)
    if not raw["supported"] and not accepted:
        raise NotSupported
    weaker = raw.get("weaker_model", False)
    if raw.get("beyond_class_10") and not accepted and not weaker:
        raise BeyondClass10("it needs a topic that comes later")
    solved = solve_pair(question)
    values = solved or {str(v["letter"]).replace("θ", "t")[:5]: float(v["value"]) for v in raw["values"][:12]}
    key = AnswerKey(chapter=min(max(int(raw["chapter"]), 1), 14), mistake=raw["mistake"][:600],
                    idea=raw["idea"][:600], corrected_line=raw["corrected_line"][:400],
                    final_answer=raw["final_answer"][:400], values=values, values_solved_by_code=bool(solved), weaker_model=weaker)

    said = {int(entry["line"]): entry["verdict"] for entry in raw["lines"]} | {i: "correct" for i in range(1, accepted + 1)}
    numbers = {i: check_line(text, values) for i, text in enumerate(_joined(lines), 1)}
    by_ai = next((i for i in range(1, len(lines) + 1) if said.get(i) == "incorrect"), None)
    # Proven means the line's own numbers, or values solved here rather than by the model.
    proven = next((i for i, (true, used) in numbers.items() if i > accepted and true is False and (not used or solved)), None)

    checks = []
    first = min((i for i in (by_ai, proven) if i), default=None)
    for i, text in enumerate(lines, 1):
        true, _ = numbers[i]
        if first and i > first and said.get(i) == "carried":
            status, note = "follows", "Built on the line to look at first"
        elif first and i > first:
            status, note = "not_assessed", "Comes after the line to look at first"
        elif i == first:
            status, note = "invalid", ("The numbers on this line don't agree" if i == proven
                                       else "This may not follow from the lines above")
        elif said.get(i) == "correct":
            status, note = "valid", "Checked by AI, and the numbers agree" if true else "Checked by AI"
        else:
            status, note = "unread", "Could not be checked with confidence"
        checks.append(StepCheck(step_number=i, expression=text[:200], status=status, note=note))

    if first is None:
        unclear = [c for c in checks if c.status == "unread"]
        if unclear or not lines:
            return key, checks, _diagnosis(key, "unknown", DISAGREE, ["Some lines could not be checked"])
        if not raw["finished"]:
            key.mistake = "The working is correct so far but not finished."
            return key, checks, unfinished(key)
        return key, checks, ErrorDiagnosis(
            rule="none", title="No error found", error_category="none", affected_skills=[],
            explanation="No line looked wrong.", evidence=["The AI found no wrong line"]
            + (["The numbers agree on every line that could be recalculated"]
               if any(true for true, _ in numbers.values()) else []), confidence=0.7)

    category = raw["error_category"] if raw["error_category"] not in ("none", "incomplete_reasoning") else "unknown"
    true, used = numbers[first]
    if first == proven and first == by_ai:
        confidence, evidence = BOTH_AGREE, ["The AI and the recalculated numbers both point to this line"]
    elif first == proven:
        confidence, evidence = CALCULATION_ONLY, ["Recalculating this line gives a different result",
                                                  "The AI did not flag it first"]
        # The model's explanation is about some other line, or about nothing.
        key.mistake, key.idea, key.corrected_line = "The numbers on this line don't agree.", "", ""
        category = "unknown" if used else "arithmetic"
    elif true is False:
        confidence, evidence = 0.75, ["The AI flagged this line", "It does not fit the values the AI worked out"]
    elif true is True and category != "arithmetic":
        confidence, evidence = AI_ONLY, ["The AI flagged this line",
                                         "Its sums are right, so the method is the more likely problem"]
    elif true is True:
        confidence, evidence = DISAGREE, ["The AI flagged this line, but its numbers agree"]
    else:
        confidence, evidence = AI_ONLY, ["The AI flagged this line", "There was nothing here to recalculate"]
    if weaker and first != proven:
        confidence = DISAGREE
        evidence.append("The main AI model is at its limit, and the smaller one is not trusted alone")
    if confidence < CLARIFY_BELOW:
        checks[first - 1].status, checks[first - 1].note = "unread", "Not sure about this line. It may be right"
    return key, checks, _diagnosis(key, category, confidence, evidence, first)


EXPLAIN = prompts.load("explain_solution")
EXPLAIN_SCHEMA = {"type": "object", "properties": {
    "steps": {"type": "array", "items": {"type": "object", "properties": {
        "line": {"type": "string"}, "why": {"type": "string"}}}},
    "sure": {"type": "boolean"}}}


def explain(session: Session) -> list[str]:
    """Only the main model may do this. Raises LLMUnavailable if it can't, or if its numbers are wrong."""
    key = session.key
    raw = llm.generate_json(EXPLAIN, "\n".join([
        f"Question: {session.current_question}", f"Line the student is stuck on: {session.working_line}",
        *([f"Student's working: {' | '.join(c.expression for c in session.checks)}"] if not session.used_items else
          [f"Correct final answer: {key.final_answer}"])]), EXPLAIN_SCHEMA, effort="medium", timeout=60, fallback=False)
    steps = [(str(s["line"]).strip(), str(s["why"]).strip()) for s in raw["steps"][:10]]
    known = key.values if key.values_solved_by_code else None
    if any(guardrails.unsafe_text(text) for step in steps for text in step):
        raise llm.LLMUnavailable("The working broke a guardrail.")
    if not steps or not raw["sure"] or any(check_line(line, known)[0] is False for line in _joined([s[0] for s in steps])):
        raise llm.LLMUnavailable("The working could not be confirmed.")
    return [f"{line}  ({why.rstrip('.')})" if why else line for line, why in steps]


def read_reply(session: Session, reply: str, tutor_message: str) -> ReplyReading:
    key = session.key
    def squash(text: str) -> str:
        return re.sub(r"[\s*×]", "", normalise(text).lower())

    def same(a: str, b: str) -> bool:
        return bool(b) and re.sub(r"\((\w+/\w+)\)", r"\1", squash(a)) == re.sub(r"\((\w+/\w+)\)", r"\1", squash(b))

    rows = [row for row in reply.replace(";", "\n").split("\n") if "=" in row]
    for row in rows:
        true, used = check_line(row, key.values)
        if true is False and (not used or key.values_solved_by_code):
            session.key.mistake = "The numbers on this line don't agree."
            session.key.idea = ""
            return ReplyReading("error", f"Wrote {row.strip()[:200]}, but the numbers don't agree", "math check",
                                diagnosis=_diagnosis(key, "arithmetic" if not used else "unknown", CALCULATION_ONLY,
                                                     ["Recalculating this line gives a different result"]))

    # A line that can be confirmed here doesn't need the model's opinion.
    # When only the ending is missing, the model has to say whether this is the end.
    fixing = session.phase == "tutoring" and session.diagnosis.error_category != "incomplete_reasoning"
    before = squash(session.current_question + session.working_line)
    for row in rows:
        true, used = check_line(row, key.values)
        # A line miscopied from the question is fixed by writing what the question says, so that one isn't "copying".
        fixed = same(row, key.corrected_line) and not same(row, session.working_line)
        if fixing and (fixed or (squash(row) not in before and true and used and key.values_solved_by_code)):
            return ReplyReading("correct", f"Wrote {row.strip()[:200]}", "math check", last_correct=row.strip()[:200])

    raw = llm.generate_json(REPLY, "\n".join([
        f"Question: {session.current_question}", f"Correct final answer: {key.final_answer}",
        ("Line the student was asked about. It may be right: " if session.diagnosis.requires_clarification else
         "Line that was wrong: ") + (session.working_line if session.phase == "tutoring" else
                                     "none, this is a new question"),
        *(["Correct lines so far: " + " | ".join(c.expression for c in session.checks if c.status == "valid")]
          if not session.used_items else []),
        f"It should say: {key.corrected_line or 'not known'}", f"What went wrong: {key.mistake or 'nothing yet'}",
        f"Idea needed: {key.idea or 'not known'}",
        # Evidence, not proof: these values came from the model.
        "Number check: " + ("the reply fits the correct values, so it is probably right" if any(
            check_line(row, key.values)[0] for row in rows) else "nothing to report"), f"Tutor said: {tutor_message}",
        f"Student reply: <reply>{reply}</reply>"]), REPLY_SCHEMA)
    verdict = raw["verdict"]
    if raw.get("weaker_model") and session.phase == "tutoring" and verdict in ("confirms_error", "new_error"):
        verdict = "unclear"  # not enough to tell a student they are wrong
    evidence = f"Said: {guardrails.quote(str(raw['evidence']), reply)}"
    if verdict in ("finished", "corrected"):
        return ReplyReading("correct", evidence, "language model", finished=verdict == "finished")
    if verdict in ("confirms_error", "new_error") and (verdict == "new_error" or session.phase == "transfer"):
        # The right line for this question stays known, so a later fix can still be recognised.
        key.mistake, key.idea = raw["mistake"][:600], raw["idea"][:600]
        return ReplyReading("error", evidence, "language model", diagnosis=_diagnosis(
            key, "unknown" if not key.mistake else "conceptual", AI_ONLY, ["The AI flagged this reply"]))
    return ReplyReading(verdict if verdict in ("understands", "confirms_error") else "unclear", evidence,
                        "language model")
