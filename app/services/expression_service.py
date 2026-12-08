"""Expression preparation and bounded point evaluation, independent of HTTP.

Solvers and future graph orchestration must share prepare_expression.
Point samples preserve domain failures; they are not a continuity-aware graph
polyline and must not be joined across asymptotes by a future graph sampler.
"""
from dataclasses import dataclass
from typing import Iterable

from app.math_engine.derivative import compile_derivative
from app.math_engine.derivative_evaluation import CompiledDerivative
from app.math_engine.errors import ExpressionDomainError, ExpressionErrorCode, ExpressionResourceError
from app.math_engine.expression_evaluation import finite_real_input
from app.math_engine.expressions import CompiledExpression, compile_expression
from app.math_engine.numerical_guards import SAMPLING_POINT_CEILING


@dataclass(frozen=True, slots=True)
class ExpressionSample:
    x: float
    value: float | None
    error_code: ExpressionErrorCode | None = None
    reason: str | None = None


def prepare_expression(source: str) -> CompiledExpression:
    """Validate syntax and compile without testing or simplifying the domain."""
    return compile_expression(source)


def evaluate_expression(expression: CompiledExpression, x: float) -> float:
    """Evaluate an already prepared expression without parsing it again."""
    return expression(x)


def prepare_derivative(expression: CompiledExpression) -> CompiledDerivative:
    """Compile d/dx once from the prepared tree, retaining its original domain."""
    return compile_derivative(expression)


def sample_expression(expression: CompiledExpression, xs: Iterable[float]) -> tuple[ExpressionSample, ...]:
    """Evaluate a bounded iterable once, retaining each point's domain failure.

    Invalid/nonfinite x values fail the request. A valid x outside the function
    domain yields a sample with value=None and a structured error instead.
    """
    samples: list[ExpressionSample] = []
    for x in xs:
        if len(samples) >= SAMPLING_POINT_CEILING:
            raise ExpressionResourceError(f"Request at most {SAMPLING_POINT_CEILING} sample points.")
        value = finite_real_input(x)
        try:
            samples.append(ExpressionSample(value, expression(value)))
        except ExpressionDomainError as error:
            samples.append(ExpressionSample(value, None, error.code, error.reason))
    return tuple(samples)
