"""Spot questions beyond Class 10 without using the AI.

Only clear cases are refused here. The AI checker can also call a question too advanced.
"""
import re

from .mathematics.numeric import NotNumeric, evaluate, clean

ADVANCED = {
    "inverse trigonometric functions": r"@(sin|cos|tan)",
    "calculus": r"∫|\bd/d[a-z]\b|\bd[a-z]/d[a-z]\b|\b(differentiate|integrate|derivative|integral)\b|\blim(it)?\b\s*[a-z(_]*\s*(→|->|tends)",
    "logarithms": r"\b(log|ln)\b",
    "general solutions": r"\bgeneral solutions?\b",
    "matrices": r"\bmatri(x|ces)\b",
}
TRIG = re.compile(r"cosec|sin|cos|tan|sec|cot")


class BeyondClass10(ValueError):
    pass


def check_scope(question: str) -> None:
    text = clean(question)
    for topic, pattern in ADVANCED.items():
        if re.search(pattern, text, re.I):
            raise BeyondClass10(f"it needs {topic}")
    if _needs_other_angles(question):
        raise BeyondClass10("no angle used in Class 10 solves this equation. If the question asks for something else, type all of it")


def _needs_other_angles(question: str) -> bool:
    """A bare trigonometric equation that no whole angle from 0° to 90° satisfies."""
    asked = re.search(r"\bsolve\b", question, re.I)
    bare = re.sub(r"\b(solve( the equation)?|for)\b|\bfor [a-zA-Zθ]\b|[:.]\s*$", " ",
                  re.sub(r"\bsolve for [a-zA-Zθ]\b[.:]?", " ", question, flags=re.I), flags=re.I)
    text = clean(bare).strip(" .:\n").lower()
    if text.count("=") != 1 or not (asked or len(TRIG.findall(text)) > 1) or not TRIG.search(text):
        return False  # "sin A = 3/4" alone is usually given so that other ratios can be found
    letters = set(re.findall(r"[a-z]+", TRIG.sub(" ", text).replace("sqrt", " ").replace("pi", " ")))
    if len(letters) != 1 or len(letter := letters.pop()) != 1:
        return False
    left, right = text.split("=")
    tried = False
    for angle in range(91):
        try:
            a, b = (evaluate(side, {letter: angle}) for side in (left, right))
        except NotNumeric:
            continue
        tried = True
        if abs(a - b) < 1e-9 * max(1, abs(a), abs(b)):
            return False
    return tried
