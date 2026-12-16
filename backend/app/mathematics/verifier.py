"""Walk through the student's lines and find the first unsupported change."""
from dataclasses import dataclass

from ..schemas import MathStep, StepCheck
from .parser import Line, UnsupportedMath, parse_line
from .transformations import equivalent, is_finished, loses_solutions, same_writing


@dataclass
class Verification:
    checks: list[StepCheck]
    first_invalid: int | None  # step_number
    before: Line | None  # last correct line (before the mistake, if any)
    after: Line | None  # the mistaken line
    finished: bool
    progressed: bool  # at least one correct line that is not a copy
    unread_before_error: bool
    lost_solution: bool


def verify(question: str, steps: list[MathStep]) -> Verification:
    """Raises UnsupportedMath if the question itself cannot be read."""
    current = parse_line(question)
    variable = current.variable
    result = Verification([], None, current, None, False, False, False, False)
    unread = False

    for step in steps:
        def add(status, note):
            result.checks.append(StepCheck(
                step_number=step.step_number, expression=step.expression, status=status, note=note))

        try:
            line = parse_line(step.expression)
            if line.kind != current.kind:
                raise UnsupportedMath("This line mixes an equation with an expression")
            if line.variable and variable and line.variable != variable:
                raise UnsupportedMath(f"This line uses {line.variable}, the question uses {variable}")
        except UnsupportedMath as error:
            unread = True
            add("unread", str(error))
            continue

        if result.first_invalid is not None:
            if equivalent(current, line):
                add("follows", "Consistent with the line above, so the earlier error carries through")
            else:
                add("not_assessed", "Comes after the first error")
            current = line
        elif equivalent(current, line):
            copied = same_writing(current, line)
            add("valid", "Same as the line above" if copied else "Follows from the line above")
            result.progressed = result.progressed or not copied
            result.finished = is_finished(line)
            result.before = current = line
        else:
            result.first_invalid = step.step_number
            result.after = line
            result.finished = False
            result.unread_before_error = unread
            result.lost_solution = loses_solutions(current, line)
            add("invalid", "Does not follow from the line above")
            current = line
    return result
