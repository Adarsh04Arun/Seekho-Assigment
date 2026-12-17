import re

from pydantic import ValidationError

from .. import llm, prompts
from ..mathematics.parser import UnsupportedMath, parse_line
from ..schemas import ExtractedProblem, MathStep

CONFIRM_BELOW = 0.85

READING = {"confidence": {"type": "number"}, "ambiguities": {"type": "array", "items": {"type": "string"}}}

QUESTION = prompts.load("read_question")
QUESTION_SCHEMA = {
    "type": "object",
    "properties": {"upright": {"type": "boolean"}, "question_text": {"type": "string"},
                   "question_expression": {"type": "string"}, **READING},
}

WORKING = prompts.load("read_working")
WORKING_SCHEMA = {
    "type": "object",
    "properties": {
        "upright": {"type": "boolean"},
        "line_count": {"type": "integer"},  # asked first, so a line left out can be noticed
        "student_steps": {"type": "array", "items": {
            "type": "object",
            "properties": {"expression": {"type": "string"}, "explanation": {"type": "string"}},
            "required": ["expression", "explanation"]}},
        **READING},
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


def letters_in(question: str) -> list[str]:
    """Single letters used in the maths, to tell a curly x from an n."""
    text = re.sub(r"\([a-d]\)|\b[aA]\s+(?=[a-z]{2})", " ", question)
    return sorted(set(re.findall(r"(?<![A-Za-z])[A-Za-z](?![A-Za-z])", text)))


def tidy(text: str) -> str:
    # The model sometimes escapes characters twice, as in "1/\\u221a2".
    text = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m[1], 16)), str(text))
    text = re.sub(r"[\x00-\x09\x0b-\x1f]", " ", text.replace("\\n", "\n").replace("^°", "°"))
    return re.sub(r"^\s*(=>|⇒|→|∴|>)\s*", "", text).strip()


def tidy_line(text: str) -> str:
    line = re.sub(r"\s*(?:[—–]+\s*(?:\(\d\)|[①-⑨])|[①-⑨])\s*$", "", tidy(text))  # "x + y = 5 — (1)"
    line = re.sub(r"\s*(?:[·•]+|(?<=\d)\.)$", "", line)
    # Students often write "=" for "so". "= 7/x = 5" is a new equation, not more of the last line.
    if line.startswith("=") and "=" in line[1:] and re.search(r"[A-Za-z]", line):
        line = line[1:].strip()
    return line


def extract(question: bytes, attempt: bytes) -> ExtractedProblem:
    """Read each photo on its own. Seeing both, the model "corrects" the working to match the question."""
    asked = llm.generate_json(QUESTION, "Copy this question.", QUESTION_SCHEMA, images=[(image_type(question), question)])
    letters = letters_in(tidy(asked.get("question_text", "")) + " " + tidy(asked.get("question_expression", "")))
    work = llm.generate_json(
        WORKING, "Copy this working." + (f" The question uses these letters: {', '.join(letters)}." if letters else ""),
        WORKING_SCHEMA, images=[(image_type(attempt), attempt)])
    try:
        steps = [(tidy_line(s["expression"]), (s.get("explanation") or "")[:500] or None) for s in work["student_steps"]]
        ambiguities = [str(a)[:200] for a in [*asked["ambiguities"][:5], *work["ambiguities"][:5]]]
        # The model sometimes lists this note as a line of working.
        cut_off = any(re.search(r"\bphoto cuts off\b", text, re.I) for text in [*ambiguities, *(s[0] for s in steps)])
        steps = [s for s in steps if s[0] and not re.search(r"\bphoto cuts off\b", s[0], re.I)][:20]
        if cut_off:
            ambiguities = [a for a in ambiguities if "cuts off" not in a.lower()]
            ambiguities.insert(0, "The photo cuts off your working. Add the missing lines, or check what is here.")
        elif int(work.get("line_count", 0)) > len(steps):
            ambiguities.insert(0, "Some lines of your working may be missing. Add any that aren't here.")
        for i, (text, _) in enumerate(steps, 1):
            if re.search(r"(?<![\d.])\d+\s+\d+(?![\d\s]*/)", text):  # a mixed number such as 2 1/2 is fine
                ambiguities.append(f"Line {i} has two numbers side by side. Check it against your photo.")
        confidence = min(max(min(float(asked["confidence"]), float(work["confidence"])), 0), 1)
        problem = ExtractedProblem(
            question_text=tidy(asked["question_text"])[:1500],
            question_expression=tidy(asked["question_expression"]),
            student_steps=[MathStep(step_number=i, expression=text, explanation=note)
                           for i, (text, note) in enumerate(steps, 1)],
            extraction_confidence=confidence, ambiguities=ambiguities,
            photos_upright=bool(asked.get("upright", True) and work.get("upright", True)))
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
