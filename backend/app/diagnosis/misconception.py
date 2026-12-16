"""Turn a verification result into a hedged diagnosis."""
from ..mathematics.transformations import buggy_candidates, match_strength, single_difference
from ..mathematics.verifier import Verification
from ..schemas import ErrorDiagnosis
from .skill_map import MISCONCEPTIONS

CLARIFY_BELOW = 0.55
# Hand-set, not calibrated: how far each kind of match is trusted.
CONFIDENCE = {"exact": 0.85, "implied": 0.6}


def build(rule: str, confidence: float, evidence: list[str], step: int | None = None,
          alternatives: list[str] | None = None) -> ErrorDiagnosis:
    info = MISCONCEPTIONS[rule]
    return ErrorDiagnosis(
        first_suspected_step=step, rule=rule, title=info["title"],
        error_category=info["category"], affected_skills=info["skills"],
        explanation=info["explanation"], evidence=evidence,
        alternatives=[MISCONCEPTIONS[a]["title"] for a in alternatives or []],
        confidence=round(confidence, 2), requires_clarification=confidence < CLARIFY_BELOW)


def no_error(evidence: list[str], confidence: float) -> ErrorDiagnosis:
    return ErrorDiagnosis(
        rule="none", title="No error found", error_category="none", affected_skills=[],
        explanation="Every line that could be checked follows from the one before it.",
        evidence=evidence, confidence=confidence)


def diagnose(result: Verification) -> ErrorDiagnosis:
    unread = [c.step_number for c in result.checks if c.status == "unread"]
    if result.first_invalid is None:
        if unread or not result.checks:
            return build("unknown", 0.3, [f"Could not read line {n}" for n in unread]
                         or ["No working was given"])
        if not result.finished:
            return build("incomplete", 0.9, [f"The last correct line is {result.before.text}"])
        return no_error(["All lines keep the same solution"
                         if result.before.kind == "equation" else "All lines have the same value"], 0.95)

    before, after, step = result.before, result.after, result.first_invalid
    evidence = [f"{before.text} and {after.text} "
                + ("have different solutions" if before.kind == "equation" else "are not equal")]

    if result.lost_solution:
        return build("lost_solution", 0.8, evidence + ["One correct solution is kept, another is lost"], step)

    strengths: dict[str, str] = {}
    for candidate in buggy_candidates(before):
        strength = match_strength(candidate, after)
        if strength and strengths.get(candidate.rule) != "exact":
            strengths[candidate.rule] = strength

    if strengths:
        best = "exact" if "exact" in strengths.values() else "implied"
        rules = [rule for rule, strength in strengths.items() if strength == best]
        confidence = CONFIDENCE[best] - 0.2 * (len(rules) - 1)
        evidence.append("Applying this mistake to the previous line gives exactly what was written"
                        if best == "exact" else
                        "This mistake followed by correct steps leads to what was written")
        if len(rules) > 1:
            evidence.append("More than one mistake explains this line")
        rule, others = rules[0], rules[1:]
    elif difference := single_difference(before, after):
        kind, other_side_same = difference
        rule, others = ("sign_slip" if kind == "sign" else "arithmetic_slip"), []
        confidence = 0.75 if other_side_same else 0.5
        evidence.append("Only one sign is different" if kind == "sign" else "Only one number is different")
    else:
        rule, others, confidence = "unknown", [], 0.3
        evidence.append("No known mistake explains this line")

    if result.unread_before_error:
        confidence -= 0.2
        evidence.append("An earlier line could not be read")
    return build(rule, max(confidence, 0.1), evidence, step, others)
