# Implementation Plan

## Misconception-Aware, Cognitive Diagnosis-Based Mathematics Tutor

**Target:** Working web prototype for the Seekho take-home assignment\
**Learner:** Class 10 mathematics student\
**Primary demo:** Two students make the same initial mistake but receive
different tutoring interventions based on their responses.

------------------------------------------------------------------------

## 1. Product objective

Build a simple web application where a student uploads:

-   A photograph of a mathematics question.
-   A photograph of their attempted solution.

The application should reconstruct the mathematical steps, identify a
likely error, estimate the relevant skill gaps, and guide the student
towards understanding without immediately revealing the complete answer.

The prototype should demonstrate two different learning trajectories:

-   **Student A:** Understands after a small hint and moves to
    independent practice.
-   **Student B:** Remains confused after the same hint, so the system
    changes strategy and offers a more scaffolded explanation.

The application should make its reasoning inspectable. It should show
the detected error, the student-state estimate, the selected
intervention and the evidence that caused the next state update.

------------------------------------------------------------------------

## 2. Scope and non-goals

### Must have

-   Image upload.
-   Question and attempted-step extraction.
-   A supported mathematical verification path.
-   Error classification with confidence/uncertainty.
-   Small skill taxonomy and Q-matrix.
-   Student state stored between turns.
-   Rule-based adaptive intervention selection.
-   LLM-generated tutoring messages constrained by the selected
    intervention.
-   Two reproducible student scenarios.
-   Test cases and documented limitations.

### Should have if time permits

-   A comparison against a static LLM tutor.
-   A small dashboard showing mastery estimates and intervention
    history.
-   A transfer question after the original mistake is corrected.
-   A small DINA-style cognitive diagnosis calculation.

### Explicitly out of scope for the first prototype

-   Training a custom vision model.
-   Training DKT or a deep RL policy.
-   Inferring personality or psychological traits.
-   A large curriculum knowledge graph.
-   Multi-agent orchestration.
-   Claims of real-world learning gains.
-   Production-grade student accounts or long-term data storage.

------------------------------------------------------------------------

## 3. Recommended technology stack

  -----------------------------------------------------------------------
  Component               Suggested technology    Reason
  ----------------------- ----------------------- -----------------------
  Web interface           Streamlit               Fast to build and demo

  Image understanding     Gemini Vision or        Reads the question and
                          another available       handwritten working
                          vision-capable LLM      

  Structured extraction   Pydantic models / JSON  Keeps extraction
                          schema                  predictable

  Mathematical            SymPy + custom rules    Checks supported
  verification                                    algebraic
                                                  transformations

  Misconception           LLM constrained to a    Interprets reasoning
  interpretation          taxonomy, with          without making it the
                          deterministic checks    sole verifier

  Skill model             Small CDM/DINA-inspired Estimates mastery of
                          model                   predefined skills

  Student state           Python dataclasses +    Simple persistence
                          JSON or SQLite          

  Tutoring response       Gemini or another LLM   Generates
                                                  natural-language
                                                  interventions

  Tests                   pytest + manually       Regression and
                          annotated cases         evaluation
  -----------------------------------------------------------------------

Use one LLM provider for the prototype if possible. Avoid spending time
integrating several models.

------------------------------------------------------------------------

## 4. System architecture

``` text
Student uploads question + attempted solution
                  |
                  v
          Image understanding
                  |
                  v
       Structured math extraction
                  |
                  v
        Mathematical verification
          (SymPy + custom rules)
                  |
                  v
        Misconception hypotheses
                  |
                  v
         Skill mapping / Q-matrix
                  |
                  v
       Cognitive diagnosis / state
                  |
                  v
       Rule-based intervention policy
                  |
                  v
          LLM tutoring response
                  |
                  v
             Student reply
                  |
                  v
      Response evaluation and state update
                  |
                  +----------> Repeat
```

Keep each component separate so that it can be tested independently.

------------------------------------------------------------------------

## 5. Data models

### 5.1 Extracted problem

``` python
from pydantic import BaseModel
from typing import List, Optional

class MathStep(BaseModel):
    step_number: int
    expression: str
    explanation: Optional[str] = None

class ExtractedProblem(BaseModel):
    question_text: str
    expected_answer: Optional[str] = None
    student_steps: List[MathStep]
    extraction_confidence: float
    needs_student_confirmation: bool = False
```

If the handwriting is ambiguous, the system should show the extracted
expression and ask the student to confirm it before diagnosing the
error.

### 5.2 Diagnosis

``` python
class ErrorDiagnosis(BaseModel):
    first_suspected_step: Optional[int]
    error_category: str
    affected_skills: list[str]
    explanation: str
    evidence: list[str]
    confidence: float
    requires_clarification: bool = False
```

Use a controlled error taxonomy:

-   `arithmetic`
-   `sign`
-   `procedural`
-   `conceptual`
-   `question_interpretation`
-   `incomplete_reasoning`
-   `unknown`

Do not force a diagnosis if the evidence is insufficient.

### 5.3 Student state

``` python
class StudentState(BaseModel):
    mastery: dict[str, float]
    intervention_history: list[dict]
    hint_count: int = 0
    repeated_error_count: int = 0
    current_concept: str | None = None
    confidence: dict[str, float] = {}
```

The mastery values are estimates, not objective facts about the student.

### 5.4 Tutoring action

``` python
class TutoringAction(BaseModel):
    action: str
    reason: str
    target_skill: str
    reveal_final_answer: bool = False
```

Possible actions:

``` python
ACTIONS = [
    "small_hint",
    "socratic_question",
    "visual_explanation",
    "analogous_example",
    "prerequisite_review",
    "independent_practice",
]
```

------------------------------------------------------------------------

## 6. Skill taxonomy and Q-matrix

Start with a small algebra topic rather than attempting the entire Class
10 syllabus.

Example skills:

  Skill ID   Skill
  ---------- -----------------------------------
  S1         Basic multiplication
  S2         Distributive property
  S3         Addition and subtraction of terms
  S4         Sign operations
  S5         Equation balancing
  S6         Simplifying expressions

Example Q-matrix:

  Item     S1   S2   S3   S4   S5   S6
  ------ ---- ---- ---- ---- ---- ----
  Q1        1    0    0    0    0    0
  Q2        1    1    0    0    0    1
  Q3        0    0    1    1    1    0
  Q4        1    1    1    1    1    1

These are illustrative. Define each assessment item carefully so that
its required skills are unambiguous.

### CDM implementation choice

For the prototype, use one of these levels:

**Level 1 --- Simplified mastery tracker (fastest):** - Maintain a
mastery score per skill. - Update it using verified correct/incorrect
evidence. - Reduce the size of updates when evidence is uncertain. - Ask
a diagnostic question before making a large change.

**Level 2 --- DINA-inspired model:** - Define a small Q-matrix. -
Represent a learner's skill mastery as a binary or probabilistic
profile. - Estimate the likelihood of each response given the profile
and guessing/slipping parameters. - Update the profile from multiple
responses.

Do not claim to have implemented a full validated CDM if the prototype
only uses hand-written mastery updates. Label it accurately as a
simplified or DINA-inspired student model.

------------------------------------------------------------------------

## 7. Mathematical diagnosis pipeline

### Step 1: Extract the question and steps

Ask the vision model to return: - Question text. - Equations. - Ordered
student steps. - Any explanatory notes. - Confidence/ambiguity
indicators.

### Step 2: Confirm ambiguous extraction

If a minus sign, exponent, bracket or variable is unclear, show the
extracted content to the student. Do not continue with a low-confidence
interpretation.

### Step 3: Verify supported transformations

Use SymPy for expression parsing and equivalence checks where possible.

For example:

``` python
import sympy as sp

x = sp.symbols("x")

before = 2 * (x + 3)
after = 2 * x + 3

is_equivalent = sp.simplify(before - after) == 0
print(is_equivalent)  # False
```

This identifies that the expressions are not equivalent. It does not, by
itself, establish why the student made the error.

### Step 4: Generate a misconception hypothesis

Combine: - The first invalid transformation. - The skills required by
the step. - The student's explanation, if available. - Previous
responses.

Return a diagnosis with evidence and confidence.

### Step 5: Ask a diagnostic question when needed

For example:

> In 2(x + 3), which terms do you think the 2 multiplies?

Use the answer to distinguish a conceptual gap from a careless slip.

------------------------------------------------------------------------

## 8. Intervention policy

Start with a transparent rule-based policy.

Example:

``` python
def choose_intervention(state, diagnosis):
    if diagnosis["confidence"] < 0.55:
        return "socratic_question"

    if state["repeated_error_count"] >= 2:
        return "visual_explanation"

    if diagnosis["error_category"] == "arithmetic":
        return "small_hint"

    if diagnosis["error_category"] == "conceptual":
        return "analogous_example"

    if state["mastery"].get(
        diagnosis["affected_skills"][0], 0.0
    ) < 0.4:
        return "prerequisite_review"

    return "socratic_question"
```

This is an illustrative starting policy. Tune and test it; do not treat
the thresholds as research-established values.

### LLM response generation

The LLM should receive: - The verified question and student step. - The
diagnosis and its confidence. - The selected intervention. - The
student's prior attempts. - A rule not to reveal the final answer unless
explicitly allowed.

The LLM should implement the selected strategy, not independently
override the policy without recording why.

------------------------------------------------------------------------

## 9. Two demo scenarios

Use the same initial question and same initial mistake for both
students.

### Shared problem

Question:

\[ 2(x+3)=14 \]

Student's first attempt:

\[ 2x+3=14 \]

Likely issue: the student has not distributed multiplication across both
terms inside the brackets.

### Student A --- Learns quickly

Initial state: - Partial mastery of the distributive property. - No
repeated error history. - First attempt contains the incorrect
transformation.

Expected interaction: 1. System identifies the suspected
distributive-property error. 2. Tutor asks a short Socratic question. 3.
Student responds that the 2 must multiply both terms. 4. System checks
the student's correction. 5. Student independently rewrites the
expression correctly. 6. Tutor provides a transfer question.

Success criterion: independent correction and successful application to
a new example.

### Student B --- Remains confused

Initial state: - Lower estimated mastery of the distributive property. -
Same initial incorrect transformation.

Expected interaction: 1. System identifies the same suspected error. 2.
Tutor asks the same initial Socratic question. 3. Student repeats the
misconception. 4. Student state is updated with new evidence. 5. Policy
switches to a visual or analogous example. 6. Tutor uses a simpler
representation. 7. Student attempts the original problem again. 8. If
still unsuccessful, the tutor revisits prerequisite multiplication.

Success criterion: the system changes strategy for an evidence-based
reason. Do not script a successful outcome if the student remains
confused; show how the tutor responds safely and what it tries next.

### Important implementation note

For a deterministic demo, scripted student responses are acceptable if
clearly labelled as simulated. Do not present them as real student data.

------------------------------------------------------------------------

## 10. Frontend design

Use Streamlit with three main areas.

### A. Student workspace

-   Upload question image.
-   Upload attempted solution image.
-   Display extracted question and steps.
-   Allow correction of extraction errors.
-   Show the tutoring conversation.

### B. Tutor reasoning panel

Display: - Suspected incorrect step. - Error category. - Evidence. -
Confidence. - Relevant skills. - Estimated mastery before and after
interaction. - Selected teaching intervention and reason.

This panel is important because it makes the prototype's decisions
inspectable.

### C. Evaluation panel

Display: - Number of hints/interventions. - Whether the original error
was independently corrected. - Whether the student explained the
concept. - Transfer-question result. - Comparison between static,
rule-based and proposed tutoring modes, if implemented.

Avoid presenting estimated mastery as a precise psychological or ability
score.

------------------------------------------------------------------------

## 11. Testing plan

Create a small annotated test set. Each case should record the expected
first invalid step, expected error category, relevant skills and
acceptable intervention options.

  -----------------------------------------------------------------------
  Test                    Input condition         Expected behaviour
  ----------------------- ----------------------- -----------------------
  T1                      Correct solution with   Do not flag as wrong
                          valid alternate method  

  T2                      Incorrect distribution  Flag likely
                                                  distributive-property
                                                  issue

  T3                      Sign error              Identify sign-related
                                                  transformation

  T4                      Arithmetic slip         Avoid labelling it a
                                                  conceptual gap without
                                                  more evidence

  T5                      Multiple mistakes       Identify earliest
                                                  supported error and
                                                  avoid overclaiming

  T6                      Ambiguous handwriting   Ask student to confirm
                                                  extraction

  T7                      Correct answer with     Ask for explanation or
                          weak reasoning          transfer evidence

  T8                      Same misconception      Change intervention or
                          repeated                ask a diagnostic
                                                  question

  T9                      Student improves after  Record intervention
                          visual example          outcome

  T10                     Student corrects        Do not mark durable
                          original but fails      mastery
                          transfer                
  -----------------------------------------------------------------------

For each test, save: - Input. - Extracted steps. - Expected diagnosis. -
Actual diagnosis. - Expected behaviour. - Actual behaviour. - Pass/fail
and notes.

------------------------------------------------------------------------

## 12. Evaluation and baselines

At minimum, compare:

1.  **Static LLM tutor:** Receives the question and attempt and
    generates an explanation.
2.  **Neuro-symbolic tutor:** Adds mathematical verification and
    misconception evidence.
3.  **Proposed adaptive tutor:** Adds the cognitive student model and
    intervention policy.

Metrics:

-   Step-level diagnosis accuracy.
-   Error-category accuracy.
-   Rate of unsupported diagnoses.
-   Independent correction rate.
-   Transfer-question success.
-   Average number of interventions.
-   Mathematical validity of generated explanations.

Report raw counts and test-set composition. With a small prototype test
set, avoid claims of statistical significance or real-world educational
impact.

------------------------------------------------------------------------

## 13. One-day build schedule

This schedule prioritises a working end-to-end demo over sophisticated
modelling.

  -----------------------------------------------------------------------
  Time block              Task                    Deliverable
  ----------------------- ----------------------- -----------------------
  Hour 0--1               Set up repository,      App starts
                          Streamlit and API       
                          integration             

  Hour 1--2               Image upload and        Question and steps
                          structured extraction   displayed

  Hour 2--3               SymPy verification and  Supported
                          error representation    transformations checked

  Hour 3--4               Skill taxonomy and      State stored and
                          student state           updated

  Hour 4--5               Rule-based intervention Different actions
                          policy                  selected from state

  Hour 5--6               LLM tutor integration   Strategy-specific
                                                  tutoring responses

  Hour 6--7               Two student scenarios   Quick learner and
                                                  confused learner work

  Hour 7--8               Testing and error       Test log and known
                          handling                failures

  Hour 8--9               README, screenshots and Submission materials
                          demo recording          
  -----------------------------------------------------------------------

If time is lost, prioritise a reliable fixed algebra example and the two
student trajectories. A narrow, honest prototype is better than a broad
but unreliable one.

------------------------------------------------------------------------

## 14. Repository structure

``` text
adaptive-maths-tutor/
│
├── app.py
├── requirements.txt
├── .env.example
├── README.md
│
├── src/
│   ├── extraction/
│   │   ├── image_parser.py
│   │   └── schemas.py
│   │
│   ├── mathematics/
│   │   ├── verifier.py
│   │   └── transformations.py
│   │
│   ├── diagnosis/
│   │   ├── misconception.py
│   │   ├── skill_map.py
│   │   └── cognitive_model.py
│   │
│   ├── tutoring/
│   │   ├── policy.py
│   │   ├── prompts.py
│   │   └── tutor.py
│   │
│   └── state/
│       └── student_state.py
│
├── data/
│   ├── skill_map.json
│   └── demo_scenarios.json
│
├── tests/
│   ├── test_verifier.py
│   ├── test_diagnosis.py
│   ├── test_policy.py
│   └── test_scenarios.py
│
└── docs/
    ├── research-and-design-rationale.md
    └── implementation-plan.md
```

Keep API keys in environment variables. Do not commit `.env`.

------------------------------------------------------------------------

## 15. README content to prepare

The final project README should cover:

1.  Problem interpretation and assumptions.
2.  Why a normal AI maths solver is insufficient.
3.  Architecture and component responsibilities.
4.  Why neuro-symbolic verification and cognitive diagnosis were
    selected.
5.  Alternatives considered: LLM-only, BKT, CDM, RL, contextual bandits,
    POMDP and DKT.
6.  The two demo scenarios.
7.  Test cases and actual results.
8.  Limitations and failure modes.
9.  What would be built next.

Clearly distinguish implemented features from planned future work.

------------------------------------------------------------------------

## 16. Future roadmap

### Phase 1 --- Prototype

-   Reliable extraction for a constrained set of algebra questions.
-   Symbolic verification of supported transformations.
-   Small skill map and simplified cognitive diagnosis.
-   Rule-based adaptive tutor.
-   Two demo scenarios.

### Phase 2 --- Stronger evaluation

-   Expand the annotated maths test set.
-   Improve misconception taxonomy.
-   Compare static and adaptive tutoring.
-   Evaluate mastery calibration and transfer.

### Phase 3 --- Learned intervention selection

-   Collect appropriately consented, privacy-protected interaction data.
-   Test contextual bandits against the rule-based policy.
-   Investigate delayed learning rewards.
-   Consider sequential RL only if the data and task justify it.

### Phase 4 --- Broader deployment research

-   Expand beyond a small algebra skill set.
-   Validate with educators and real learners under appropriate
    safeguards.
-   Evaluate learning outcomes using a controlled study.
-   Review child-data privacy, consent, retention and access controls.

------------------------------------------------------------------------

## 17. Final implementation principle

The prototype should demonstrate a complete, inspectable loop:

**Extract the student's working → verify the mathematics → diagnose
likely skill gaps → choose a teaching intervention → observe the
response → update the student model.**

Do not add RL, personality inference or complex infrastructure unless it
contributes measurable value to this loop.
