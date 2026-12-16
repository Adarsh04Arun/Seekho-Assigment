import re

from pydantic import ValidationError

from .. import llm, prompts
from ..mathematics.parser import UnsupportedMath, parse_line
from ..schemas import ExtractedProblem, MathStep

CONFIRM_BELOW = 0.85

SYSTEM = prompts.load("read_photos")

SCHEMA = {
    "type": "object",
    "properties": {
        "photos_upright": {"type": "boolean"},
        "question_text": {"type": "string"},
        "question_expression": {"type": "string"},
        "student_steps": {"type": "array", "items": {
            "type": "object",
            "properties": {"expression": {"type": "string"}, "explanation": {"type": "string"}},
            "required": ["expression", "explanation"]}},
        "confidence": {"type": "number"},
        "ambiguities": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["photos_upright", "question_text", "question_expression", "student_steps", "confidence", "ambiguities"],
}


def image_type(data: bytes) -> str | None:
    """Trust the file's own bytes, not the name or header the browser sent."""
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def extract(question: bytes, attempt: bytes) -> ExtractedProblem:
    raw = llm.generate_json(
        SYSTEM, "The first photo is the question. The second photo is the student's working.", SCHEMA,
        images=[(image_type(data), data) for data in (question, attempt)])
    def tidy(text: str) -> str:
        # The model sometimes escapes characters twice, as in "1/\\u221a2".
        text = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m[1], 16)), str(text))
        return re.sub(r"^\s*(=>|⇒|→|∴)\s*", "", text.replace("\\n", "\n").replace("^°", "°")).strip()

    try:
        ambiguities = [str(a)[:200] for a in raw["ambiguities"]][:20]
        confidence = min(max(float(raw["confidence"]), 0), 1)
        problem = ExtractedProblem(
            question_text=tidy(raw["question_text"])[:1500],
            question_expression=tidy(raw["question_expression"]),
            student_steps=[MathStep(step_number=i, expression=tidy(s["expression"]),
                                    explanation=(s.get("explanation") or "")[:500] or None)
                           for i, s in enumerate(raw["student_steps"][:20], 1)],
            extraction_confidence=confidence, ambiguities=ambiguities,
            photos_upright=bool(raw.get("photos_upright", True)))
    except (AttributeError, KeyError, TypeError, ValueError, ValidationError) as error:
        raise llm.LLMUnavailable("The photos could not be turned into lines of working.") from error

    # Only plain algebra can be test-read here. Other chapters rely on the student's check.
    unreadable = False
    if "\n" in problem.question_expression or problem.question_expression.count("=") > 1:
        # Several equations are a question in themselves, so keep them with the instruction.
        if problem.question_expression not in problem.question_text:
            problem.question_text = f"{problem.question_text}\n{problem.question_expression}".strip()[:1500]
        problem.question_expression = ""
    # "If sin A + cos A = 1, find ..." must keep its instruction. "Solve" and "Simplify" add nothing.
    rest = problem.question_text.replace(problem.question_expression, " ")
    rest = re.sub(r"\b(solve|simplify|expand|find|the|equation|value|of|for|and|q(uestion)?|[a-z])\b", " ", rest, flags=re.I)
    if problem.question_expression and problem.question_expression in problem.question_text and re.search(r"[A-Za-z]{2,}", rest):
        problem.question_expression = ""
    try:
        parse_line(problem.question_expression)
        for step in problem.student_steps:
            parse_line(step.expression)
    except UnsupportedMath:
        unreadable = bool(problem.question_expression)
    unclear = any("[?]" in step.expression for step in problem.student_steps)
    problem.needs_student_confirmation = bool(
        ambiguities or unclear or not problem.photos_upright or unreadable or confidence < CONFIRM_BELOW or not problem.student_steps)
    return problem
