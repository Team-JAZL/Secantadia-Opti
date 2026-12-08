"""Finite real evaluation of validated nodes, without dynamic code execution."""
from dataclasses import dataclass, field
import math

from .errors import ExpressionDomainError, ExpressionUnderflowError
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


def _finite(value: float, *, reject_zero: bool = False) -> float:
    if not math.isfinite(value):
        raise ExpressionDomainError("The expression produced a nonfinite result; use a smaller input or expression.")
    if reject_zero and value == 0:
        raise ExpressionUnderflowError("A nonzero expression value underflowed to zero; an exact root cannot be established.")
    return value


def _evaluate(node: Node, x: float, *, reject_underflow: bool = False) -> float:
    if isinstance(node, Number):
        return node.value
    if isinstance(node, Name):
        return x if node.name == "x" else CONSTANTS[node.name]
    if isinstance(node, Unary):
        value = _evaluate(node.operand, x, reject_underflow=reject_underflow)
        return -value if node.operator == "-" else value
    if isinstance(node, Binary):
        left = _evaluate(node.left, x, reject_underflow=reject_underflow)
        right = _evaluate(node.right, x, reject_underflow=reject_underflow)
        if node.operator == "+":
            return _finite(left + right)
        if node.operator == "-":
            return _finite(left - right)
        if node.operator == "*":
            return _finite(left * right, reject_zero=reject_underflow and left != 0 and right != 0)
        if node.operator == "/":
            if right == 0:
                raise ExpressionDomainError("Division by zero is undefined at this x.")
            return _finite(left / right, reject_zero=reject_underflow and left != 0)
        if left == 0 and right == 0:
            raise ExpressionDomainError("0^0 is undefined under the real-function domain policy.")
        if left == 0 and right < 0:
            raise ExpressionDomainError("Zero cannot be raised to a negative power.")
        if left < 0 and not right.is_integer():
            raise ExpressionDomainError("A negative base requires an integer exponent in real arithmetic.")
        try:
            result = math.pow(left, right)
        except (ValueError, OverflowError) as error:
            raise ExpressionDomainError("The power is outside the finite real domain.") from error
        return _finite(result, reject_zero=reject_underflow and left != 0)
    if isinstance(node, Call):
        value = _evaluate(node.argument, x, reject_underflow=reject_underflow)
        if node.name == "sqrt" and value < 0:
            raise ExpressionDomainError("sqrt requires a nonnegative argument.")
        if node.name in {"ln", "log"} and value <= 0:
            raise ExpressionDomainError(f"{node.name} requires a positive argument.")
        if node.name == "tan" and abs(math.cos(value)) <= TAN_POLE_COSINE_TOLERANCE:
            raise ExpressionDomainError("tan is undefined at or too close to an odd multiple of pi/2 (radians).")
        try:
            result = FUNCTIONS[node.name](value)
        except (ValueError, OverflowError) as error:
            raise ExpressionDomainError(f"{node.name} is outside the finite real domain at this x.") from error
        return _finite(result, reject_zero=reject_underflow and node.name == "exp")
    # Construction validates every node; retain a structured failure if misused.
    raise ExpressionDomainError("The compiled expression contains an unsupported node.")


@dataclass(frozen=True, slots=True)
class CompiledFunction:
    source: str
    ast: Node
    has_underflowed_literal: bool = False
    canonical: str = field(init=False)

    def __post_init__(self) -> None:
        validate_ast(self.ast)
        object.__setattr__(self, "canonical", render_canonical(self.ast))

    def __call__(self, x: float, /) -> float:
        return _evaluate(self.ast, finite_real_input(x))

    def evaluate_for_solver(self, x: float, /) -> float:
        """Reuse the AST while refusing detectable underflow as a root shortcut.

        Ordinary evaluation and point sampling retain their established float
        behavior. This checked path evaluates once, with no reparse or probing.
        """
        value = finite_real_input(x)
        if self.has_underflowed_literal:
            raise ExpressionUnderflowError("A nonzero number literal underflowed to zero; an exact root cannot be established.")
        return _evaluate(self.ast, value, reject_underflow=True)
