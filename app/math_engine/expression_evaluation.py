"""Finite real evaluation of validated nodes, without dynamic code execution."""
from dataclasses import dataclass, field
import math

from .errors import ExpressionDomainError
from .expression_ast import Binary, Call, Name, Node, Number, Unary, render_canonical, validate_ast
from .expression_symbols import CONSTANTS, FUNCTIONS


# Radians. Treat this absolute cosine band around tan poles as outside the domain.
TAN_POLE_COSINE_TOLERANCE = 1e-12


def finite_real_input(x: float) -> float:
    """Reject coercible strings, bools, complex values and nonfinite/huge inputs."""
    try:
        value = float(x) if type(x) in (int, float) else math.nan
    except OverflowError:
        value = math.nan
    if not math.isfinite(value):
        raise ExpressionDomainError("x must be a finite real number.")
    return value


def _finite(value: float) -> float:
    if not math.isfinite(value):
        raise ExpressionDomainError("The expression produced a nonfinite result; use a smaller input or expression.")
    return value


def _evaluate(node: Node, x: float) -> float:
    if isinstance(node, Number):
        return node.value
    if isinstance(node, Name):
        return x if node.name == "x" else CONSTANTS[node.name]
    if isinstance(node, Unary):
        value = _evaluate(node.operand, x)
        return -value if node.operator == "-" else value
    if isinstance(node, Binary):
        left, right = _evaluate(node.left, x), _evaluate(node.right, x)
        if node.operator == "+":
            return _finite(left + right)
        if node.operator == "-":
            return _finite(left - right)
        if node.operator == "*":
            return _finite(left * right)
        if node.operator == "/":
            if right == 0:
                raise ExpressionDomainError("Division by zero is undefined at this x.")
            return _finite(left / right)
        if left == 0 and right == 0:
            raise ExpressionDomainError("0^0 is undefined under the real-function domain policy.")
        if left == 0 and right < 0:
            raise ExpressionDomainError("Zero cannot be raised to a negative power.")
        if left < 0 and not right.is_integer():
            raise ExpressionDomainError("A negative base requires an integer exponent in real arithmetic.")
        try:
            return _finite(math.pow(left, right))
        except (ValueError, OverflowError) as error:
            raise ExpressionDomainError("The power is outside the finite real domain.") from error
    if isinstance(node, Call):
        value = _evaluate(node.argument, x)
        if node.name == "sqrt" and value < 0:
            raise ExpressionDomainError("sqrt requires a nonnegative argument.")
        if node.name in {"ln", "log"} and value <= 0:
            raise ExpressionDomainError(f"{node.name} requires a positive argument.")
        if node.name == "tan" and abs(math.cos(value)) <= TAN_POLE_COSINE_TOLERANCE:
            raise ExpressionDomainError("tan is undefined at or too close to an odd multiple of pi/2 (radians).")
        try:
            return _finite(FUNCTIONS[node.name](value))
        except (ValueError, OverflowError) as error:
            raise ExpressionDomainError(f"{node.name} is outside the finite real domain at this x.") from error
    # Construction validates every node; retain a structured failure if misused.
    raise ExpressionDomainError("The compiled expression contains an unsupported node.")


@dataclass(frozen=True, slots=True)
class CompiledFunction:
    source: str
    ast: Node
    canonical: str = field(init=False)

    def __post_init__(self) -> None:
        validate_ast(self.ast)
        object.__setattr__(self, "canonical", render_canonical(self.ast))

    def __call__(self, x: float, /) -> float:
        return _evaluate(self.ast, finite_real_input(x))
