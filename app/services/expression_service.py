# Expression preparation and bounded point evaluation, independent of HTTP.
from dataclasses import dataclass
from typing import Iterable

from app.math_engine.derivative import compile_derivative
from app.math_engine.derivative_evaluation import CompiledDerivative
from app.math_engine.errors import ExpressionDomainError, ExpressionErrorCode, ExpressionResourceError
from app.math_engine.expressions import CompiledExpression, compile_expression
from app.math_engine.numerical_guards import SAMPLING_POINT_CEILING, finite_real_input


@dataclass(frozen=True, slots=True)
class ExpressionSample:
    x: float
    value: float | None
    error_code: ExpressionErrorCode | None = None
    reason: str | None = None


# Validate syntax and compile without testing or simplifying the domain.
def prepare_expression(source: str) -> CompiledExpression:
    return compile_expression(source)


# Evaluate an already prepared expression without parsing it again.
def evaluate_expression(expression: CompiledExpression, x: float) -> float:
    return expression(x)


# Compile d/dx once from the prepared tree, retaining its original domain.
def prepare_derivative(expression: CompiledExpression) -> CompiledDerivative:
    return compile_derivative(expression)


# Evaluate a bounded iterable once, retaining each point's domain failure.
def sample_expression(expression: CompiledExpression, xs: Iterable[float]) -> tuple[ExpressionSample, ...]:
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
