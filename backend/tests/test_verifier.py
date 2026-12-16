import pytest

from app.mathematics.parser import UnsupportedMath, parse_line
from app.mathematics.transformations import equivalent, is_finished
from app.mathematics.verifier import verify
from tests.helpers import problem


@pytest.mark.parametrize("text", [
    "", "2x +", "(x + 1", "x + y = 2", "1/x = 2", "x/0 = 1", "x = 1 = 1", "9^9^9", "x^9",
    "__import__('os').system('dir')", "x" * 200, "(" * 50 + "x" + ")" * 50,
    "((((9^4)^4)^4)^4)^4", "(((x^4)^4)^4)", "99999999999999",
])
def test_rejects_unsupported_or_hostile_input(text):
    with pytest.raises(UnsupportedMath):
        parse_line(text)


@pytest.mark.parametrize("a,b,same", [
    ("2(x+3)=14", "2x + 6 = 14", True),
    ("2(x+3)=14", "14 = 2x + 6", True),
    ("2(x+3)=14", "2x + 3 = 14", False),
    ("2 × (x − 1) = 4", "2*(x-1)=4", True),
    ("x^2 = 9", "x = 3 or x = -3", True),
    ("x^2 = 9", "x = 3", False),
    ("x/2 + 1 = 3", "x + 2 = 6", True),
    ("(x+3)^2", "= x² + 6x + 9", True),
    ("-x^2", "(-x)^2", False),
])
def test_equivalence(a, b, same):
    assert equivalent(parse_line(a), parse_line(b)) is same


@pytest.mark.parametrize("text,done", [
    ("x = 4", True), ("4 = x", True), ("x = -3/2", True), ("x = 8/2", False), ("2x = 8", False),
    ("2x + 6", True), ("2(x+3)", False), ("x + x + 6", False),
])
def test_finished(text, done):
    assert is_finished(parse_line(text)) is done


def test_lines_after_the_first_error_are_not_called_new_errors():
    p = problem("2(x+3)=14", "2x+3=14", "2x=11")
    assert [c.status for c in verify(p.question_expression, p.student_steps).checks] == ["invalid", "follows"]
