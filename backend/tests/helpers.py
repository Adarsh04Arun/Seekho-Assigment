from app.schemas import ExtractedProblem, MathStep
from app.session import respond, start


def problem(question, *steps):
    return ExtractedProblem(question_expression=question, student_steps=[
        MathStep(step_number=i, expression=s) for i, s in enumerate(steps, 1)])


def begin(question, *steps):
    return start(problem(question, *steps))


def play(session, *replies):
    for reply in replies:
        session = respond(session, reply)
    return session
