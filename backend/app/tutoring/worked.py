"""Full working, shown only after hints have not helped."""
import sympy as sp

from ..mathematics.parser import X, parse_line, to_expr


def algebra(question: str) -> list[str]:
    """Worked out by SymPy, so it needs no AI."""
    line = parse_line(question)
    letter = line.variable or "x"

    def show(expr) -> str:
        return str(expr).replace("**", "^").replace("*", "").replace("x", letter)

    if line.kind == "expression":
        return [question, f"= {show(sp.expand(to_expr(line.parts[0])))}"]
    lines = [question]
    left, right = (sp.expand(to_expr(side)) for side in line.parts[0])
    lines.append(f"{show(left)} = {show(right)}")
    gap = sp.expand(left - right)
    if sp.degree(gap, X) == 1:
        a, b = gap.coeff(X, 1), -gap.coeff(X, 0)
        lines += [f"{show(a * X)} = {show(b)}", f"{letter} = {show(b / a)}"]
    elif gap.has(X):
        lines += [f"{show(gap)} = 0", f"{show(sp.factor(gap))} = 0"]
        real = sorted((r for r in sp.roots(sp.Poly(gap, X)) if r.is_real), key=float)
        lines.append(" or ".join(f"{letter} = {show(r)}" for r in real) or "There is no real solution")
    return [line for i, line in enumerate(lines) if i == 0 or line.replace(" ", "") != lines[i - 1].replace(" ", "")]
