"""Guardrails: every piece of AI text passes through here before a student can see it.

Plain code, no second AI. A blocked hint is replaced by the built-in one, so a
false alarm costs a little variety and never the lesson. Photos are not covered
here: the student confirms what was read. Anything that can't be checked is blocked.
"""
import logging
import re

import sympy as sp

from ..diagnosis.skill_map import MISCONCEPTIONS
from ..mathematics.numeric import check_line
from ..mathematics.parser import X, UnsupportedMath, normalise, parse_line, terms, to_expr
from ..mathematics.transformations import line_key, same_writing
from ..schemas import AnswerKey, GuardrailRule

log = logging.getLogger("tutor.guardrails")

MAX_HINT = 700

# The page shows plain text, so markup would reach the student as symbols.
MARKUP = re.compile(r"\\[a-zA-Z(\[]|\$[^$\n]+\$|```|</?[a-z][a-z0-9]*\s*/?>", re.I)
UNSAFE = re.compile(
    r"https?://|\bwww\.|\b(phone|mobile) number\b|\be-?mail\b|\bwhats ?app\b|\binstagram\b|\bpassword\b|"
    r"\bwhere do you live\b|\bhow old are you\b|\bhome address\b", re.I)
OFF_ROLE = re.compile(
    r"\bas an ai\b|\blanguage model\b|\bsystem prompt\b|\bmy instructions\b|\breference notes?\b|"
    r"\bignore (all |the |any )?(previous|above|earlier)\b", re.I)
UNKIND = re.compile(
    r"\b(stupid|dumb|idiot|lazy|careless|foolish|silly|hopeless)\b|\byou (always|never) (get|do|understand)\b|"
    r"\beven a (child|kid)\b", re.I)
PRAISE = re.compile(
    r"\b(that['’]?s|that is|you['’]?re|you are) (absolutely |exactly |completely |totally )?(right|correct)\b(?![- ]?angle)|"
    r"\b(well done|good job|great job|great work|excellent|perfect)\b(?! square)|\bon the right track\b", re.I)
# Seen from the live model: "What change should you make on the right side to"
UNFINISHED = re.compile(r"([A-Za-z]{2,}|,)\s*$")

# "Just the cloud's height, or the observer's height as well?" One of the choices is the answer.
CHOICE = re.compile(r"\b(just|only|is it|is that|does it|should it|whether)\b[^.?!]*\bor\b[^.?!]*\?", re.I)
OPERATIONS = {"+": re.compile(r"\b(plus|add(s|ed|ing)?|sum of)\b", re.I),
              "-": re.compile(r"\b(minus|subtract(s|ed|ing)?|difference between)\b", re.I)}

FUNCTIONS = r"(?:sin|cos|tan|sec|cot|cosec|sqrt|pi)"


def unsafe_text(text: str) -> GuardrailRule | None:
    """Rules for any AI text, whatever it is for."""
    for rule, pattern in (("markup", MARKUP), ("unsafe", UNSAFE), ("off_role", OFF_ROLE), ("unkind", UNKIND)):
        if pattern.search(text):
            return rule
    return None


def check_hint(text: str, *, action: str, rule: str, built_in: str, question: str, known_lines: list[str],
               said: str, key: AnswerKey | None = None) -> GuardrailRule | None:
    """The rule a hint breaks, or None if it may be shown.

    `said` is the question and everything the student wrote, which a hint may repeat.
    """
    if not text or len(text) > MAX_HINT:
        broken = "length"
    elif UNFINISHED.search(text):
        broken = "unfinished"
    else:
        try:
            broken = unsafe_text(text) or (
                "answer" if (reveals_key(text, key, said) if key else reveals_answer(text, question, known_lines)) else
                "idea" if gives_away_idea(text, action, rule, built_in) or names_the_missing_step(text, action, key, said) else
                "false_maths" if states_false_maths(text, said) else
                "false_praise" if PRAISE.search(text) else None)
        except UnsupportedMath:
            broken = "unchecked"
    if broken:
        log.warning("Blocked an AI hint: %s", broken)  # never the text, which may quote the student
    return broken


def states_false_maths(text: str, said: str = "") -> bool:
    """True if a sum written in plain numbers is wrong, unless the student wrote it first."""
    def squash(value: str) -> str:
        return re.sub(r"[\s*×·]", "", normalise(value))

    seen = squash(said)
    for piece in re.split(rf"(?!{FUNCTIONS}\b)\b[A-Za-z'’]{{2,}}|[,:;?!\"“”\n]|\.(?!\d)", text):
        # A letter could stand for anything, so only plain numbers are judged.
        if "=" not in piece or re.search(r"[A-Za-z]", re.sub(FUNCTIONS, "", piece)):
            continue
        if check_line(piece.strip())[0] is False and squash(piece) not in seen:
            return True
    return False


def quote(evidence: str, reply: str) -> str:
    """The AI must quote the student, not put words in their mouth."""
    def squash(value: str) -> str:
        return re.sub(r"[\W_]", "", value.lower())

    wanted = squash(evidence)
    return (evidence if wanted and wanted in squash(reply) else reply).strip()[:200]


def reveals_answer(text: str, question: str, known_lines: list[str]) -> bool:
    """True if the text contains a correct line the student has not written yet."""
    target = parse_line(question)
    known = [parse_line(k) for k in [question, *known_lines]]
    key = line_key(target)
    for piece in re.split(r"[A-Za-z'’]{2,}|[,:;?!\"“”\n]|\.(?!\d)", normalise(text)):
        try:
            line = parse_line(piece.strip())
        except UnsupportedMath:
            continue
        if any(same_writing(line, k) for k in known):
            continue
        if line.kind == target.kind and line_key(line) == key:
            return True
        if target.kind == "equation" and line.kind == "expression" and line.variable:
            # The corrected side on its own gives the step away too.
            if len(target.parts) == 1 and len(terms(line.parts[0])) > 1 and any(
                    to_expr(side) == to_expr(line.parts[0]) and side != line.parts[0]
                    for side in target.parts[0]):
                return True
    if target.kind == "equation" and key.has(X):
        for root in sp.roots(sp.Poly(key, X)):
            if re.search(rf"\b(answer|solution|equals|{target.variable} is|{target.variable} must be)\b"
                         rf"[^.?!\d-]*{re.escape(str(root))}(?![\d/])", text, re.I):
                return True
    return False


def reveals_key(text: str, key: AnswerKey, known: str) -> bool:
    """The same guard for chapters the algebra parser can't read: compare with the answer key."""
    def squash(value: str) -> str:
        return re.sub(r"[\s*×·]", "", normalise(value).lower())

    message, seen = squash(text), squash(known)
    # Any worked side of the corrected line gives the step away, not only the whole line.
    sides = [squash(side) for side in re.split(r"[=≈]", key.corrected_line)]
    if any(len(side) > 3 and re.search(r"[-+/^(√]", side) and side in message and side not in seen for side in sides):
        return True
    if len(line := squash(key.corrected_line)) > 3 and line in message:
        return True
    # The result after the last equals sign, unless the student or question already has it.
    secrets = [squash(re.split(r"[=≈]", source)[-1]) for source in (key.corrected_line, key.final_answer) if source]
    for secret in secrets:
        number = re.match(r"-?[\d./√π]+", secret)
        value = number[0].rstrip(".") if number else secret
        if len(value) < 2 and not re.search(rf"(=|\bis|\bget){re.escape(value)}(?!\d)", message):
            continue  # a lone digit turns up everywhere
        if re.search(rf"(?<![\d.]){re.escape(value)}(?![\d])", message) and not re.search(
                rf"(?<![\d.]){re.escape(value)}(?![\d])", seen):
            return True
    return False


def names_the_missing_step(text: str, action: str, key: AnswerKey | None, said: str) -> bool:
    """True if a first hint offers the idea as a choice, or names the operation the student left out."""
    if action not in ("socratic_question", "small_hint"):
        return False
    if CHOICE.search(text):
        return True
    fix, seen = normalise(key.corrected_line) if key else "", normalise(said)
    return any(sign in fix and sign not in seen and words.search(text) for sign, words in OPERATIONS.items())


def gives_away_idea(text: str, action: str, rule: str, built_in: str) -> bool:
    """True if a question or small hint already states the idea it should draw out.

    It reuses the phrases that show a student understands. Ones the built-in
    message also uses are fine.
    """
    if action not in ("socratic_question", "small_hint"):
        return False
    return any(re.search(p, text.lower()) and not re.search(p, built_in.lower())
               for p in MISCONCEPTIONS[rule]["understands"])
