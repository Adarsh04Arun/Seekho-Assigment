"""A small DINA-style cognitive diagnosis model.

A learner is a profile: each skill mastered or not. An item is
expected to be right only if every skill it needs is mastered, apart from slips
and lucky guesses. Mastery of a skill is the posterior probability summed over
profiles.

Simplifications: slip, guess and priors are chosen by hand, not fitted to data;
prior skills are independent; and the model does not represent learning over
time, so a correct answer after a hint only counts as weaker evidence.
"""
from itertools import product

from ..schemas import Evidence, StudentState
from .skill_map import SKILLS

SLIP = 0.1
GUESS = 0.2
GUESS_AFTER_HINT = 0.4
IDS = list(SKILLS)
MAX_LINKED = 10  # 2^10 profiles at most


def estimate(prior: dict[str, float], evidence: list[Evidence]) -> dict[str, float]:
    # Priors are independent, so a skill with no evidence keeps its prior exactly.
    # Only skills that have been observed need to be enumerated together.
    linked = [s for s in IDS if any(s in item.skills for item in evidence)][:MAX_LINKED]
    evidence = [item for item in evidence if set(item.skills) <= set(linked)]
    result = {s: round(min(max(prior.get(s, 0.5), 0.02), 0.98), 4) for s in IDS}
    if not linked:
        return result
    profiles = [dict(zip(linked, bits)) for bits in product((0, 1), repeat=len(linked))]
    weights = []
    for profile in profiles:
        weight = 1.0
        for skill in linked:
            p = min(max(prior.get(skill, 0.5), 0.02), 0.98)
            weight *= p if profile[skill] else 1 - p
        for item in evidence:
            able = all(profile[s] for s in item.skills)
            p_correct = 1 - item.slip if able else item.guess
            likelihood = p_correct if item.correct else 1 - p_correct
            weight *= likelihood ** item.weight  # weak evidence moves the estimate less
        weights.append(weight)
    total = sum(weights)
    return result | {skill: round(sum(w for w, p in zip(weights, profiles) if p[skill]) / total, 4)
                     for skill in linked}


def new_state(prior: dict[str, float]) -> StudentState:
    return StudentState(prior=prior, mastery=estimate(prior, []))


def observe(state: StudentState, skills: list[str], correct: bool, weight: float, note: str,
            hinted: bool = False) -> None:
    state.evidence.append(Evidence(
        skills=skills, correct=correct, guess=GUESS_AFTER_HINT if hinted else GUESS,
        slip=SLIP, weight=weight, note=note[:500]))
    state.mastery = estimate(state.prior, state.evidence)
