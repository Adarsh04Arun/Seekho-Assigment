"""Equivalence checks and 'buggy rules'.

A buggy rule applies a known student mistake to the previous line. If the result
matches what the student wrote, that is evidence for the misconception. It is
evidence only: the same line can have more than one cause.
"""
from dataclasses import dataclass

import sympy as sp

from .parser import X, Line, terms, to_expr


@dataclass(frozen=True)
class Candidate:
    rule: str
    value: tuple  # (left, right) for equations, (expr,) for expressions


def _poly(equation) -> sp.Expr:
    return sp.expand(to_expr(equation[0]) - to_expr(equation[1]))


def solution_key(expr: sp.Expr):
    """Equal keys mean equal solution sets: the monic square-free part."""
    expr = sp.expand(expr)
    if not expr.has(X):
        return sp.Integer(0) if expr == 0 else sp.Integer(1)
    return sp.Poly(sp.sqf_part(expr, X), X).monic().as_expr()


def line_key(line: Line):
    if line.kind == "expression":
        return to_expr(line.parts[0])
    product = sp.Integer(1)
    for equation in line.parts:
        product *= _poly(equation)
    return solution_key(product)


def equivalent(a: Line, b: Line) -> bool:
    return a.kind == b.kind and line_key(a) == line_key(b)


def loses_solutions(before: Line, after: Line) -> bool:
    if before.kind != "equation" or after.kind != "equation":
        return False
    p, q = line_key(before), line_key(after)
    if not (p.has(X) and q.has(X)) or p == q:
        return False
    return sp.rem(p, q, X) == 0


def same_writing(a: Line, b: Line) -> bool:
    return a.text.replace(" ", "").replace("*", "") == b.text.replace(" ", "").replace("*", "")


def _is_number(node) -> bool:
    return not to_expr(node).has(X)


def is_finished(line: Line) -> bool:
    """x = number for equations; collected, bracket-free form for expressions."""
    if line.kind == "equation":
        def simple(node):
            if node[0] == "neg":
                node = node[1]
            if node[0] == "div":
                return (node[1][0] == node[2][0] == "num"
                        and (node[1][1] / node[2][1]).denominator == abs(node[2][1]))
            return node[0] == "num"
        return all(
            (left == ("var",) and simple(right)) or (right == ("var",) and simple(left))
            for left, right in line.parts
        )
    node = line.parts[0]

    def has_sum_inside(n):
        return n[0] in ("add", "sub") or any(
            isinstance(child, tuple) and has_sum_inside(child) for child in n[1:])

    pieces = [piece for _, piece in terms(node)]
    return (not any(has_sum_inside(piece) for piece in pieces)
            and len(pieces) == max(1, len(sp.Add.make_args(to_expr(node)))))


# ---- rules inside one side -------------------------------------------------

def _local_bugs(node):
    """Yield (rule, replacement expression) for mistakes made at this node."""
    kind = node[0]
    if kind == "mul":
        for factor, bracket in ((node[1], node[2]), (node[2], node[1])):
            inner = terms(bracket)
            k = to_expr(factor)
            if len(inner) < 2 or k == 1:
                continue
            values = [sign * to_expr(term) for sign, term in inner]
            first_only = k * values[0] + sum(values[1:])
            last_only = sum(values[:-1]) + k * values[-1]
            # With k = -1 a missed multiplication *is* a sign error.
            yield ("sign_distribution" if k == -1 else "partial_distribution"), first_only
            if k != -1:
                yield "partial_distribution", last_only
            if not k.has(X) and k < 0:
                yield "sign_distribution", k * values[0] - k * sum(values[1:])
    if kind == "neg" and len(terms(node[1])) > 1:
        values = [sign * to_expr(term) for sign, term in terms(node[1])]
        yield "sign_distribution", -values[0] + sum(values[1:])
    if kind == "sub":
        bracket, k = node[2], sp.Integer(1)
        if bracket[0] == "mul" and not to_expr(bracket[1]).has(X):
            k, bracket = to_expr(bracket[1]), bracket[2]
        inner = terms(bracket)
        if len(inner) > 1:
            values = [sign * to_expr(term) for sign, term in inner]
            yield "sign_distribution", to_expr(node[1]) - k * values[0] + k * sum(values[1:])
    if kind == "pow" and node[2] == 2 and len(terms(node[1])) == 2:
        a, b = [sign * to_expr(term) for sign, term in terms(node[1])]
        yield "square_of_sum", a ** 2 + b ** 2
        yield "square_of_sum", a ** 2 - b ** 2
    if kind in ("add", "sub"):
        pieces = [sign * to_expr(term) for sign, term in terms(node)]
        numbers = [p for p in pieces if not p.has(X)]
        linear = [p for p in pieces if p.has(X) and sp.degree(p, X) == 1 and p.subs(X, 0) == 0]
        if numbers and linear and len(numbers) + len(linear) == len(pieces):
            yield "combine_unlike_terms", sum(linear) + sum(numbers) * X


def _side_bugs(node):
    """Apply one mistake anywhere in a side; the rest of the side stays correct."""
    for rule, value in _local_bugs(node):
        yield rule, sp.expand(value)
    kind = node[0]
    if kind in ("add", "sub", "mul", "div"):
        a, b = to_expr(node[1]), to_expr(node[2])
        join = {"add": lambda p, q: p + q, "sub": lambda p, q: p - q,
                "mul": lambda p, q: p * q, "div": lambda p, q: p / q}[kind]
        for rule, value in _side_bugs(node[1]):
            yield rule, sp.expand(join(value, b))
        if kind != "div":
            for rule, value in _side_bugs(node[2]):
                yield rule, sp.expand(join(a, value))
    elif kind == "neg":
        for rule, value in _side_bugs(node[1]):
            yield rule, sp.expand(-value)


def _equation_bugs(left, right):
    for rule, value in _side_bugs(left):
        yield Candidate(rule, (value, to_expr(right)))
    for rule, value in _side_bugs(right):
        yield Candidate(rule, (to_expr(left), value))

    for a, b in ((to_expr(left), to_expr(right)), (to_expr(right), to_expr(left))):
        pieces = sp.Add.make_args(a)
        if len(pieces) > 1:
            for term in pieces:
                yield Candidate("transpose_sign", (a - term, b + term))
                yield Candidate("one_sided_operation", (a - term, b))
        if a.has(X) and len(pieces) == 1 and sp.degree(a, X) == 1 and not b.has(X):
            k = a.coeff(X)
            if k not in (0, 1, -1):
                for wrong in (b, b - k, b * k) + ((k / b,) if b != 0 else ()):
                    if wrong != b / k:
                        yield Candidate("coefficient_isolation", (X, wrong))


def buggy_candidates(line: Line) -> list[Candidate]:
    if line.kind == "expression":
        true_value = to_expr(line.parts[0])
        return [Candidate(rule, (value,)) for rule, value in _side_bugs(line.parts[0])
                if value != true_value]
    if len(line.parts) != 1:
        return []
    true_key = line_key(line)
    return [c for c in _equation_bugs(*line.parts[0])
            if solution_key(c.value[0] - c.value[1]) != true_key]


def match_strength(candidate: Candidate, student: Line) -> str | None:
    """'exact' if the student wrote this result, 'implied' if it leads there."""
    if student.kind == "expression":
        if len(candidate.value) != 1:
            return None
        return "exact" if sp.expand(candidate.value[0] - to_expr(student.parts[0])) == 0 else None
    if len(student.parts) != 1 or len(candidate.value) != 2:
        return None
    left, right = (to_expr(side) for side in student.parts[0])
    a, b = candidate.value
    if (a, b) == (left, right) or (a, b) == (right, left):
        return "exact"
    return "implied" if solution_key(a - b) == solution_key(left - right) else None


def single_difference(before: Line, after: Line) -> tuple[str, bool] | None:
    """('sign' | 'number', other side untouched) when one coefficient is off."""

    def compare(p, q):
        gap = sp.expand(p - q)
        if gap == 0 or len(sp.Add.make_args(gap)) != 1:
            return None
        power = sp.degree(gap, X) if gap.has(X) else 0
        a, b = (sp.Poly(e, X).coeff_monomial(X ** power) for e in (p, q))
        return "sign" if a == -b else "number"

    if before.kind != after.kind or len(before.parts) != 1 or len(after.parts) != 1:
        return None
    if before.kind == "expression":
        found = compare(to_expr(before.parts[0]), to_expr(after.parts[0]))
        return (found, True) if found else None

    l1, r1 = (to_expr(s) for s in before.parts[0])
    l2, r2 = (to_expr(s) for s in after.parts[0])
    for same_a, same_b, p, q in ((l1, l2, r1, r2), (r1, r2, l1, l2)):
        if same_a == same_b and (found := compare(p, q)):
            return found, True
    # Otherwise line up the leading coefficients. Any two linear equations can be
    # made to differ in one number by scaling, so only allow scaling for ax = b.
    p, q = sp.expand(l1 - r1), sp.expand(l2 - r2)
    if p.has(X) and q.has(X) and sp.degree(p, X) == sp.degree(q, X):
        scale = sp.LC(q, X) / sp.LC(p, X)
        single_step = {len(sp.Add.make_args(l1)), len(sp.Add.make_args(r1))} == {1} and l1.has(X) != r1.has(X)
        if (scale == 1 or single_step) and (found := compare(sp.expand(p * scale), q)):
            return found, False
    return None
