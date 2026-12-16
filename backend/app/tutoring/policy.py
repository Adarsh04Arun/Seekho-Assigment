"""Transparent rules that pick the next teaching move.

The thresholds are starting points for a prototype, not research findings.
"""
from ..diagnosis.misconception import CLARIFY_BELOW
from ..diagnosis.skill_map import SKILLS
from ..schemas import ErrorDiagnosis, StudentState, TutoringAction

WEAK_PREREQUISITE = 0.4


def choose_intervention(state: StudentState, diagnosis: ErrorDiagnosis) -> TutoringAction:
    target = diagnosis.affected_skills[0]
    tried = [r.action for r in state.intervention_history
             if r.target_skill == target and not r.resolved and r.action != "independent_practice"]

    def act(action, reason, skill=target):
        return TutoringAction(action=action, reason=reason, target_skill=skill)

    if not tried:
        if diagnosis.confidence < CLARIFY_BELOW:
            return act("socratic_question", "The cause is uncertain, so ask before explaining.")
        if diagnosis.error_category == "arithmetic":
            return act("small_hint", "This looks like a slip, so a light nudge should be enough.")
        if diagnosis.rule == "incomplete" or (
                diagnosis.rule == "general" and diagnosis.error_category == "incomplete_reasoning"):
            return act("small_hint", "The working is correct so far and only needs finishing.")
        return act("socratic_question", "First sign of this error, so ask a question that tests the idea.")

    prerequisite = SKILLS[target]["prerequisite"]
    weak = prerequisite and state.mastery[prerequisite] < WEAK_PREREQUISITE
    ladder = ["visual_explanation", "prerequisite_review", "analogous_example"] if weak else [
        "visual_explanation", "analogous_example", "prerequisite_review"]
    for action in ladder:
        if action in tried:
            continue
        last = tried[-1].replace("_", " ")
        reason = f"The {last} did not resolve it, so change the approach."
        if action == "prerequisite_review" and weak:
            reason += (f" The estimate for {SKILLS[prerequisite]['name'].lower()} is low"
                       f" ({state.mastery[prerequisite]:.0%}), so go back to it first.")
        return act(action, reason)
    return act("human_support", "Every available strategy has been tried, so a teacher should step in.")
