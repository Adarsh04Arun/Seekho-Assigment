"""Write the tutor's message for the action the policy chose."""
import json
import re

from .. import knowledge, llm, prompts
from ..diagnosis.skill_map import MISCONCEPTIONS, SKILLS
from ..schemas import AnswerKey, AreaModel, ErrorDiagnosis, GuardrailRule, Message, Source, TutoringAction
from . import guardrails

HUMAN_SUPPORT = ("We have looked at {prev} in several ways and it is still not clicking. That is useful to know. "
                 "Show this page to your teacher, so they can see what we tried.")

CHAPTER_HINTS = json.loads((knowledge.DATA / "chapter_hints.json").read_text(encoding="utf-8"))

SYSTEM = prompts.load("write_hint")
# What each strategy may and may not say. Without this the model tends to explain the rule at once.
STRATEGY = prompts.load_json("hint_strategies")
SCHEMA = {"type": "object",
          "properties": {"message": {"type": "string"}, "used_notes": {"type": "array", "items": {"type": "string"}}},
          "required": ["message", "used_notes"]}


def template(action: str, rule: str, working_line: str, chapter: int | None = None) -> str:
    text = HUMAN_SUPPORT if action == "human_support" else MISCONCEPTIONS[rule][action]
    if chapter:
        text = CHAPTER_HINTS[f"C{chapter}"].get(action, text)
    return text.replace("{prev}", working_line)


def area_model(working_line: str) -> AreaModel | None:
    """The bracket in the student's line as a labelled, unfilled rectangle."""
    match = re.search(r"(?<![\d.])(\d+)\s*\*?\s*\(([^()]+)\)(?!\s*\^)", working_line)
    if not match:
        return None
    pieces = re.findall(r"[+-]?[^+-]+", match.group(2).replace(" ", ""))
    # A negative width makes no sense as a rectangle, so those stay text-only.
    if not 2 <= len(pieces) <= 4 or any(p.startswith("-") for p in pieces):
        return None
    return AreaModel(multiplier=match.group(1), terms=[p.removeprefix("+") for p in pieces])


def tutor_message(action: TutoringAction, diagnosis: ErrorDiagnosis, question: str, working_line: str,
                  student_line: str | None, history: list[Message], use_llm: bool,
                  key: AnswerKey | None = None) -> Message:
    # A slip in a sum needs the sum checked again, not the chapter's ideas.
    chapter = key.chapter if key and diagnosis.error_category not in ("arithmetic", "incomplete_reasoning") else None
    text, source = template(action.action, diagnosis.rule, working_line, chapter), "template"
    if key and action.action == "small_hint" and diagnosis.error_category == "incomplete_reasoning":
        text = f"Your working is right so far, up to {working_line}. What is left to find?"
    unsure = bool(key and diagnosis.requires_clarification)
    if unsure:
        text = ("Show me your first line of working." if working_line == question else
                f"I'm not sure about this line: {working_line}. It may be right. How did you get it?")
    visual = (area_model(working_line) if action.action == "visual_explanation"
              and diagnosis.rule == "partial_distribution" else None)

    sources: list[Source] = []
    blocked: GuardrailRule | None = None

    if use_llm and llm.configured() and action.action != "human_support" and not unsure:
        if key:
            notes = knowledge.search_text(f"{question} {key.mistake} {key.idea}", key.chapter, textbook=1)
        else:
            notes = knowledge.search(diagnosis.rule, action.target_skill, working_line)
        reference = "\n".join(f"[{n['id']}] {n['title']}: {n['text']}" for n in notes)
        recent = "\n".join(f"{m.role}: {m.text}" for m in history[-6:])
        try:
            raw = llm.generate_json(SYSTEM, (
                f"Question: {question}\n"
                + (f"Line to look at: {working_line}\nIdea to lead them to, never to state: {key.idea}\n" if key else
                   f"Last correct line: {working_line}\nStudent's next line: {student_line or 'none yet'}\n")
                +                 f"Possible error: {diagnosis.explanation} (confidence {diagnosis.confidence})\n"
                f"Skill: {SKILLS[action.target_skill]['name']}\nStrategy: {STRATEGY[action.action]}\n"
                f"Example of this strategy: {text}\n"
                + ("A blank area diagram is shown beside your message.\n" if visual else "")
                + f"Reference notes:\n{reference}\n"
                f"Conversation so far:\n{recent}"), SCHEMA, timeout=20,
                # In testing the smaller model stated false maths outside simple algebra. Use the main one
                # there, and the built-in message when it is at its limit.
                wording=key is None, fallback=key is None)
            written = str(raw.get("message", "")).strip()
            known = [working_line] + ([student_line] if student_line else [])
            said = " ".join([question, working_line, *(m.text for m in history if m.role == "student")])
            blocked = guardrails.check_hint(
                written, action=action.action, rule=diagnosis.rule, question=question, known_lines=known, said=said,
                built_in=template(action.action, diagnosis.rule, working_line), key=key)
            if not blocked:
                text, source = written, "llm"
                used = raw.get("used_notes") or []
                sources = [Source(title=n["title"], place=n["place"]) for n in notes if n["id"] in used]
        except llm.LLMUnavailable:
            pass
    return Message(role="tutor", text=text, source=source, action=action.action, area_model=visual,
                   sources=sources, blocked=blocked)
