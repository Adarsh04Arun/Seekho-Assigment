from typing import Literal

from pydantic import BaseModel, Field

Category = Literal["arithmetic", "sign", "procedural", "conceptual", "question_interpretation",
                   "incomplete_reasoning", "unknown", "none"]
Action = Literal["small_hint", "socratic_question", "visual_explanation", "analogous_example",
                 "prerequisite_review", "independent_practice", "human_support"]
SkillId = Literal["S1", "S2", "S3", "S4", "S5", "S6"]
Probability = float


class MathStep(BaseModel):
    step_number: int = Field(ge=1, le=100)
    expression: str = Field(max_length=200)
    explanation: str | None = Field(default=None, max_length=500)


class ExtractedProblem(BaseModel):
    question_text: str = Field(default="", max_length=1000)
    question_expression: str = Field(max_length=200)
    student_steps: list[MathStep] = Field(max_length=20)
    extraction_confidence: float = Field(default=1.0, ge=0, le=1)
    needs_student_confirmation: bool = False
    ambiguities: list[str] = Field(default_factory=list, max_length=20)


class StepCheck(BaseModel):
    step_number: int
    expression: str = Field(max_length=200)
    status: Literal["valid", "invalid", "follows", "not_assessed", "unread"]
    note: str = Field(max_length=300)


class ErrorDiagnosis(BaseModel):
    first_suspected_step: int | None = None
    rule: str = Field(max_length=40)
    title: str = Field(max_length=200)
    error_category: Category
    affected_skills: list[SkillId] = Field(max_length=6)
    explanation: str = Field(max_length=1000)
    evidence: list[str] = Field(max_length=10)
    alternatives: list[str] = Field(default_factory=list, max_length=10)
    confidence: float = Field(ge=0, le=1)
    requires_clarification: bool = False


class Evidence(BaseModel):
    """One observation used by the cognitive model."""

    skills: list[SkillId] = Field(min_length=1, max_length=6)
    correct: bool
    guess: float = Field(ge=0.01, le=0.9)
    slip: float = Field(ge=0.01, le=0.5)
    weight: float = Field(ge=0, le=1)
    note: str = Field(max_length=500)


class InterventionRecord(BaseModel):
    action: Action
    target_skill: SkillId
    reason: str = Field(max_length=500)
    outcome: str | None = Field(default=None, max_length=500)


class StudentState(BaseModel):
    prior: dict[SkillId, Probability]
    mastery: dict[SkillId, Probability]
    evidence: list[Evidence] = Field(default_factory=list, max_length=80)
    intervention_history: list[InterventionRecord] = Field(default_factory=list, max_length=80)
    hint_count: int = 0
    repeated_error_count: int = 0
    current_concept: SkillId | None = None


class TutoringAction(BaseModel):
    action: Action
    reason: str = Field(max_length=500)
    target_skill: SkillId
    reveal_final_answer: bool = False


class AreaModel(BaseModel):
    """Bracket multiplication as a rectangle. Cells are left blank on purpose."""

    multiplier: str = Field(max_length=40)
    terms: list[str] = Field(max_length=6)


class Source(BaseModel):
    title: str = Field(max_length=200)
    place: str = Field(max_length=200)


class Message(BaseModel):
    role: Literal["tutor", "student"]
    text: str = Field(max_length=2000)
    source: Literal["template", "llm", "student", "simulated"]
    action: Action | None = None
    area_model: AreaModel | None = None
    sources: list[Source] = Field(default_factory=list, max_length=5)


class StateChange(BaseModel):
    turn: int
    trigger: str = Field(max_length=500)
    before: dict[SkillId, Probability]
    after: dict[SkillId, Probability]


class Session(BaseModel):
    """Everything the tutor knows. The client keeps it; the server stores nothing."""

    scenario_id: str | None = Field(default=None, max_length=40)
    problem: ExtractedProblem
    current_question: str = Field(max_length=200)
    working_line: str = Field(max_length=200)
    phase: Literal["tutoring", "transfer", "complete", "unsupported", "handed_over"]
    checks: list[StepCheck] = Field(max_length=20)
    diagnosis: ErrorDiagnosis
    state: StudentState
    action: TutoringAction
    messages: list[Message] = Field(max_length=120)
    changes: list[StateChange] = Field(default_factory=list, max_length=80)
    original_corrected: bool = False
    explained_concept: bool = False
    transfer_results: list[bool] = Field(default_factory=list, max_length=40)
    used_items: list[str] = Field(default_factory=list, max_length=40)


class DiagnoseRequest(BaseModel):
    problem: ExtractedProblem


class RespondRequest(BaseModel):
    session: Session
    reply: str = Field(min_length=1, max_length=600)
