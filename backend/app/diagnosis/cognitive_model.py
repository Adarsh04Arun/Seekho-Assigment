"""A small DINA-style cognitive diagnosis model.

A learner is one of 2^6 = 64 profiles, each skill mastered or not. An item is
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
PROFILES = [dict(zip(IDS, bits)) for bits in product((0, 1), repeat=len(IDS))]


def estimate(prior: dict[str, float], evidence: list[Evidence]) -> dict[str, float]:
    weights = []
    for profile in PROFILES:
        weight = 1.0
        for skill in IDS:
            p = min(max(prior.get(skill, 0.5), 0.02), 0.98)
            weight *= p if profile[skill] else 1 - p
        for item in evidence:
            able = all(profile[s] for s in item.skills)
            p_correct = 1 - item.slip if able else item.guess
            likelihood = p_correct if item.correct else 1 - p_correct
            weight *= likelihood ** item.weight  # weak evidence moves the estimate less
        weights.append(weight)
    total = sum(weights)
    return {skill: round(sum(w for w, p in zip(weights, PROFILES) if p[skill]) / total, 4)
            for skill in IDS}


def new_state(prior: dict[str, float]) -> StudentState:
    return StudentState(prior=prior, mastery=estimate(prior, []))


def observe(state: StudentState, skills: list[str], correct: bool, weight: float, note: str,
            hinted: bool = False) -> None:
    state.evidence.append(Evidence(
        skills=skills, correct=correct, guess=GUESS_AFTER_HINT if hinted else GUESS,
        slip=SLIP, weight=weight, note=note[:500]))
    state.mastery = estimate(state.prior, state.evidence)
