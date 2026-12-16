"""Strict parser for single-variable school algebra.

SymPy's parse_expr evaluates its input as Python, so it must never see text from
a student or a vision model. This parser accepts a small grammar, and it keeps
the written structure: SymPy would turn 2*(x+3) into 2*x+6 at once, hiding the
very step we want to inspect.

Nodes are tuples: ("num", Fraction) ("var",) ("neg", a) ("add", a, b)
("sub", a, b) ("mul", a, b) ("div", a, b) ("pow", a, int)
"""
import re
from dataclasses import dataclass
from fractions import Fraction

import sympy as sp

X = sp.Symbol("x")
MAX_LENGTH = 120
MAX_DEPTH = 20
MAX_DEGREE = 6
MAX_NUMBER = 10 ** 12

_REPLACEMENTS = {
    "−": "-", "–": "-", "—": "-", "×": "*", "·": "*", "⋅": "*", "÷": "/",
    "²": "^2", "³": "^3", "**": "^", "[": "(", "]": ")", "{": "(", "}": ")", "$": "",
}
_TOKEN = re.compile(r"\s*(?:(\d{1,9}(?:\.\d{1,6})?)|([a-zA-Z])|([-+*/^()]))")


class UnsupportedMath(ValueError):
    """The text is outside the grammar this prototype can verify."""


@dataclass(frozen=True)
class Line:
    """One written line: an expression, or one or more equations joined by 'or'."""

    kind: str  # "expression" | "equation"
    parts: tuple  # expression: (node,)   equation: ((left, right), ...)
    variable: str | None
    text: str


def normalise(text: str) -> str:
    for old, new in _REPLACEMENTS.items():
        text = text.replace(old, new)
    return text.strip()


class _Parser:
    def __init__(self, text: str):
        self.tokens: list[tuple[str, str]] = []
        self.variables: set[str] = set()
        pos = 0
        text = text.rstrip()
        while pos < len(text):
            match = _TOKEN.match(text, pos)
            if not match:
                raise UnsupportedMath(f"Cannot read '{text[pos:pos + 10].strip()}'")
            number, variable, operator = match.groups()
            if number and re.match(r"\d|\.", text[match.end():match.end() + 1] or " "):
                raise UnsupportedMath("That number is too long")
            if number:
                self.tokens.append(("num", number))
            elif variable:
                self.variables.add(variable)
                self.tokens.append(("var", variable))
            else:
                self.tokens.append(("op", operator))
            pos = match.end()
        self.i = 0
        self.depth = 0

    def peek(self):
        return self.tokens[self.i] if self.i < len(self.tokens) else ("end", "")

    def take(self):
        token = self.peek()
        self.i += 1
        return token

    def parse(self):
        node = self.sum()
        if self.peek()[0] != "end":
            raise UnsupportedMath(f"Unexpected '{self.peek()[1]}'")
        return node

    def sum(self):
        self.depth += 1
        if self.depth > MAX_DEPTH:
            raise UnsupportedMath("Too many nested brackets")
        node = self.product()
        while self.peek() in (("op", "+"), ("op", "-")):
            kind = "add" if self.take()[1] == "+" else "sub"
            node = (kind, node, self.product())
        self.depth -= 1
        return node

    def product(self):
        negatives = 0
        while self.peek() in (("op", "-"), ("op", "+")):
            negatives += self.take()[1] == "-"
        node = self.power()
        while True:
            kind, value = self.peek()
            if (kind, value) in (("op", "*"), ("op", "/")):
                self.take()
                negative = self.peek() == ("op", "-")
                if negative:
                    self.take()
                right = self.power()
                right = ("neg", right) if negative else right
                node = ("mul" if value == "*" else "div", node, right)
            elif kind in ("num", "var") or (kind, value) == ("op", "("):
                node = ("mul", node, self.power())  # implicit: 2x, 2(x+3)
            else:
                break
        if negatives % 2:
            # Keep -2(x+3) as (-2)*(x+3): that is how a student reads it.
            if node[0] == "mul" and node[1][0] == "num":
                return ("mul", ("num", -node[1][1]), node[2])
            return ("num", -node[1]) if node[0] == "num" else ("neg", node)
        return node

    def power(self):
        node = self.atom()
        if self.peek() == ("op", "^"):
            self.take()
            kind, value = self.take()
            if kind != "num" or not value.isdigit() or int(value) > 4:
                raise UnsupportedMath("Only whole-number powers up to 4 are supported")
            node = ("pow", node, int(value))
        return node

    def atom(self):
        kind, value = self.take()
        if kind == "num":
            return ("num", Fraction(value))
        if kind == "var":
            return ("var",)
        if (kind, value) == ("op", "("):
            node = self.sum()
            if self.take() != ("op", ")"):
                raise UnsupportedMath("A bracket is not closed")
            return node
        raise UnsupportedMath("The line is incomplete" if kind == "end" else f"Unexpected '{value}'")


def parse_line(text: str) -> Line:
    clean = normalise(text)
    if not clean:
        raise UnsupportedMath("The line is empty")
    if len(clean) > MAX_LENGTH:
        raise UnsupportedMath("The line is too long")
    clean = clean.removeprefix("=").strip()  # "= 2x + 6" continues an expression

    variables: set[str] = set()

    def node(source: str):
        parser = _Parser(source)
        result = parser.parse()
        variables.update(parser.variables)
        to_expr(result)  # reject unsupported division / degree early
        return result

    if "=" not in clean:
        line = ("expression", (node(clean),))
    else:
        equations = []
        for piece in re.split(r"\bor\b|,", clean):
            sides = piece.split("=")
            if len(sides) != 2:
                raise UnsupportedMath("Write one equation on each line")
            equations.append((node(sides[0]), node(sides[1])))
        line = ("equation", tuple(equations))
    if len(variables) > 1:
        raise UnsupportedMath("Only one variable is supported")
    return Line(line[0], line[1], next(iter(variables), None), clean)


def to_expr(node) -> sp.Expr:
    """Expanded SymPy value of a node, always in the symbol X."""
    kind = node[0]
    if kind == "num":
        return sp.Rational(node[1].numerator, node[1].denominator)
    if kind == "var":
        return X
    a = to_expr(node[1])
    if kind == "neg":
        return sp.expand(-a)
    if kind == "pow":
        result = sp.expand(a ** node[2])
    else:
        b = to_expr(node[2])
        if kind == "add":
            result = a + b
        elif kind == "sub":
            result = a - b
        elif kind == "mul":
            result = a * b
        else:
            if b.has(X):
                raise UnsupportedMath("Dividing by the variable is not supported")
            if b == 0:
                raise UnsupportedMath("Division by zero")
            result = a / b
        result = sp.expand(result)
    if result.has(X) and sp.degree(result, X) > MAX_DEGREE:
        raise UnsupportedMath("The degree is too high")
    # Checked at every node, so nested powers cannot grow out of control.
    if any(max(abs(n.p), n.q) > MAX_NUMBER for n in result.atoms(sp.Rational)):
        raise UnsupportedMath("The numbers are too large")
    return result


def terms(node, sign: int = 1) -> list[tuple[int, tuple]]:
    """Top-level added terms as (sign, node)."""
    if node[0] == "add":
        return terms(node[1], sign) + terms(node[2], sign)
    if node[0] == "sub":
        return terms(node[1], sign) + terms(node[2], -sign)
    return [(sign, node)]
