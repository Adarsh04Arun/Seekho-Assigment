"""Recalculate the numbers a student wrote, for any chapter.

The AI checker can be wrong, so this gives a second opinion that does not depend
on it: "22/7 * 7 * 7 = 144" is false whatever the model says. Angles are in
degrees, as they always are in Class 10.
"""
import math
import re
from itertools import product

from .parser import normalise

UNITS = re.compile(r"(?<=[\d)\s])(km/h|m/s|cm|mm|km|kg|units?|sq\.?|square|metres?|meters?|litres?|hours?|minutes?|"
                   r"seconds?|years?|degrees?|rupees|marks)\b(\^[23])?", re.I)
TRIG = {
    "sin": lambda a: math.sin(a), "cos": lambda a: math.cos(a), "tan": lambda a: math.sin(a) / _safe(math.cos(a)),
    "cosec": lambda a: 1 / _safe(math.sin(a)), "sec": lambda a: 1 / _safe(math.cos(a)),
    "cot": lambda a: math.cos(a) / _safe(math.sin(a)),
}
TOKEN = re.compile(r"\s*(?:(\d{1,12}(?:\.\d{1,9})?)|(cosec|sqrt|@sin|@cos|@tan|sin|cos|tan|sec|cot|pi)|([a-zA-Z](?:_?\d+)?)|([-+*/^()°]))")
INVERSE = {"@sin": math.asin, "@cos": math.acos, "@tan": math.atan}
PI_VALUES = (math.pi, 22 / 7, 3.14)


class NotNumeric(ValueError):
    pass


def _safe(value: float) -> float:
    if abs(value) < 1e-12:
        raise NotNumeric("not defined")
    return value


def clean(text: str) -> str:
    text = normalise(text).replace("√", " sqrt ").replace("π", " pi ").replace("₹", "").replace("θ", "t")
    text = text.replace("⁻¹", "^-1").replace("^°", "°")
    # sin^-1 is the inverse function, not 1/sin
    text = re.sub(r"(sin|cos|tan)\s*\^\s*(?:\(\s*-\s*1\s*\)|-\s*1(?!\d))|arc(sin|cos|tan)", lambda m: f" @{m[1] or m[2]} ", text)
    text = re.sub(r"(?<=\d),(?=\d{2,3}\b)", "", text)  # 1,540 and 1,00,000
    text = UNITS.sub(" ", text)
    return re.sub(r"(?<=\d)\s+m(\^[23])?\s*$", "", text)  # "51.96 m"; "10m" stays algebra


class _Evaluator:
    def __init__(self, text: str, values: dict[str, float], pi: float, tight: bool):
        self.tokens, self.values, self.pi, self.i, self.depth = [], values, pi, 0, 0
        self.tight = tight
        pos, text = 0, text.strip()
        if not text or len(text) > 300:
            raise NotNumeric
        while pos < len(text):
            match = TOKEN.match(text, pos)
            if not match:
                raise NotNumeric
            kind = ("num", "fn", "var", "op")[match.lastindex - 1]
            self.tokens.append((kind, match[match.lastindex]))
            pos = match.end()

    def peek(self):
        return self.tokens[self.i] if self.i < len(self.tokens) else ("end", "")

    def take(self):
        self.i += 1
        return self.tokens[self.i - 1] if self.i <= len(self.tokens) else ("end", "")

    def run(self) -> float:
        value = self.sum()
        if self.peek()[0] != "end" or not math.isfinite(value):
            raise NotNumeric
        return value

    def sum(self) -> float:
        self.depth += 1
        if self.depth > 20:
            raise NotNumeric
        value = self.product()
        while self.peek()[1] in ("+", "-") and self.peek()[0] == "op":
            value = value + self.product() if self.take()[1] == "+" else value - self.product()
        self.depth -= 1
        return value

    def product(self) -> float:
        sign = 1
        while self.peek() in (("op", "-"), ("op", "+")):
            sign = -sign if self.take()[1] == "-" else sign
        value = self.power()
        while True:
            kind, text = self.peek()
            if (kind, text) == ("op", "*"):
                self.take()
                value *= self.signed()
            elif (kind, text) == ("op", "/"):
                self.take()
                divisor = self.signed()
                while self.tight and (self.peek()[0] in ("num", "fn", "var") or self.peek() == ("op", "(")):
                    divisor *= self.power()
                value /= _safe(divisor)
            elif kind in ("num", "fn", "var") or (kind, text) == ("op", "("):
                value *= self.power()
            else:
                return sign * value

    def signed(self) -> float:
        if self.peek() == ("op", "-"):
            self.take()
            return -self.power()
        return self.power()

    def power(self) -> float:
        value = self.atom()
        if self.peek() == ("op", "^"):
            self.take()
            value = self.raise_to(value, self.atom())
        while self.peek() == ("op", "°"):
            self.take()
        return value

    @staticmethod
    def raise_to(value: float, exponent: float) -> float:
        if abs(exponent) > 20 or abs(value) > 1e9 or (value < 0 and exponent != int(exponent)):
            raise NotNumeric
        return _safe(value) ** exponent if exponent < 0 else value ** exponent

    def atom(self) -> float:
        kind, text = self.take()
        if kind == "num":
            return float(text)
        if kind == "var":
            if text not in self.values:
                raise NotNumeric
            return self.values[text]
        if (kind, text) == ("op", "("):
            value = self.sum()
            if self.take() != ("op", ")"):
                raise NotNumeric
            return value
        if text == "pi":
            return self.pi
        if text == "sqrt":
            value = self.power()
            if value < 0:
                raise NotNumeric
            return math.sqrt(value)
        if text in INVERSE:
            value = self.power()
            if text != "@tan" and abs(value) > 1:
                raise NotNumeric
            return math.degrees(INVERSE[text](value))
        if text in TRIG:
            exponent = 1.0
            if self.peek() == ("op", "^"):
                self.take()
                exponent = self.atom()
            angle = self.power()
            if self.tokens[self.i - 1][0] == "num" and self.peek()[0] == "var":
                angle *= self.power()  # sin 2A
            return self.raise_to(TRIG[text](math.radians(angle)), exponent)
        raise NotNumeric


def evaluate(text: str, values: dict[str, float] | None = None, pi: float = math.pi, tight: bool = False) -> float:
    """tight reads 3/4√2 as 3/(4√2) instead of (3/4)√2. People write it both ways."""
    try:
        return _Evaluator(clean(text), values or {}, pi, tight).run()
    except (OverflowError, ZeroDivisionError, RecursionError) as error:
        raise NotNumeric from error


STATEMENTS = re.compile(r"\b(?:so|then|hence|thus|therefore|and|which|gives|because|since|as|where|with)\b|[;:∴⇒→]|=>|,\s", re.I)


def check_line(text: str, values: dict[str, float] | None = None) -> tuple[bool | None, bool]:
    """Judge each statement separately: "tan 30 = h/30 so h = 17.3" makes two claims, not one chain."""
    results = [_check_statement(part, values) for part in STATEMENTS.split(text) if "=" in part or "≈" in part]
    for wanted in (False, True):
        for true, used in results:
            if true is wanted:
                return true, used
    return None, any(used for _, used in results)


def _check_statement(text: str, values: dict[str, float] | None) -> tuple[bool | None, bool]:
    """(is the chain of equalities true?, did it need `values`?). None means it can't be judged."""
    if re.search(r"[≠<>≤≥?]|!=|\bor\b|\bif\b", text):
        return None, False
    sides = [s for s in re.split(r"[=≈]", text) if s.strip()]
    if len(sides) < 2:
        return None, False
    exact = not re.search(r"\d\.\d|√|π|≈|°|sqrt|pi|sin|cos|tan|sec|cot", text)

    def judge(known):
        best = None
        for pi in PI_VALUES:
            readings = []
            for side in sides[:8]:
                found = []
                for tight in (False, True):
                    try:
                        value = evaluate(side, known, pi, tight)
                    except NotNumeric:
                        continue
                    if value not in found:
                        found.append(value)
                if found:
                    readings.append(found)
            if len(readings) < 2:
                return None
            # Where a fraction can be read two ways, the line is only wrong if every reading is.
            for results in product(*readings):
                pairs = list(zip(results, results[1:]))
                gap = max(abs(a - b) / max(abs(a), abs(b), 1e-9) if a != b else 0 for a, b in pairs)
                if all(abs(a - b) <= 0.006 for a, b in pairs):  # rounded to two places
                    gap = 0
                best = min(gap, best) if best is not None else gap
        if best <= (1e-9 if exact else 0.005):
            return True
        # Between rounding and a real error, don't guess.
        return False if exact or best > 0.02 else None

    plain = judge({})
    if plain is not None:
        # "5 = 0, so there is no solution" is sound working, not a slip.
        has_working = any(re.search(r"\d\s*[-+*/^×÷(−]|√|sqrt|sin|cos|tan", s) for s in sides)
        return (plain if plain or has_working else None), False
    return judge(values) if values else None, True


def solve_pair(question: str) -> dict[str, float] | None:
    """Solution of the only pair of linear equations in the text, worked out here."""
    equations, letters = [], set()
    for piece in re.split(r"[\n;,]|\band\b|\.\s", normalise(question)):
        piece = re.sub(r"^[^=]*[A-Za-z]{2,}[:\s]+", "", piece.strip())
        piece = re.sub(r"^\(?[ivx\d]{1,3}[.)]\s+", "", piece)
        if piece.count("=") != 1:
            continue
        found = set(re.findall(r"[a-zA-Z]", piece))
        if not 1 <= len(found) <= 2 or re.search(r"[A-Za-z]{3,}", piece):
            continue
        equations.append(piece.split("="))
        letters |= found
    if len(equations) != 2 or len(letters) != 2:
        return None
    u, v = sorted(letters)
    rows = []
    for left, right in equations:
        def f(a, b):
            return evaluate(left, {u: a, v: b}) - evaluate(right, {u: a, v: b})
        try:
            c, a, b = f(0, 0), f(1, 0) - f(0, 0), f(0, 1) - f(0, 0)
            if abs(f(2, 3) - (c + 2 * a + 3 * b)) > 1e-9 or abs(f(-5, 7) - (c - 5 * a + 7 * b)) > 1e-9:
                return None  # not linear
        except NotNumeric:
            return None
        rows.append((a, b, -c))
    (a, b, c), (d, e, f_) = rows
    determinant = a * e - b * d
    if abs(determinant) < 1e-9:
        return None
    return {u: (c * e - b * f_) / determinant, v: (a * f_ - c * d) / determinant}
