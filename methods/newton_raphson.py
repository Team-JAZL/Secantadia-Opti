"""Pure Newton recurrence over prepared callables; no differentiation rules."""
from math import isfinite

from app.math_engine.contracts import NewtonStep, SolverResult, StopCode
from app.math_engine.errors import (
    DerivativeDomainError, ExpressionDomainError, ExpressionResourceError,
    NondifferentiableError, UnsupportedDerivativeError,
)
from app.math_engine.expression_evaluation import finite_real_input
from app.math_engine.expressions import RealFunction
from app.math_engine.numerical_guards import (
    NEWTON_DERIVATIVE_ABSOLUTE_FLOOR, NumericalAbort, SolveGuard,
    residual_quality, validate_tolerance,
)


_STOP_REASONS = {
    StopCode.EXACT_ZERO: "The function evaluated to exactly zero.",
    StopCode.TOLERANCE: "The absolute step is strictly below tolerance.",
    StopCode.STAGNATION: "The approximation stopped changing while the function remained nonzero.",
    StopCode.CYCLE: "The approximations entered a repeated cycle.",
}


def solve_newton(function: RealFunction, derivative: RealFunction, *, x0: float, tolerance: float) -> SolverResult:
    """Evaluate f first; an exact root needs no derivative or completed update.

    Only finite updates with a valid candidate function value enter the trace.
    Failed attempts retain the last valid iterate and never claim convergence.
    """
    validate_tolerance(tolerance)
    guard = SolveGuard()
    trace: list[NewtonStep] = []
    current, value = None, None

    def finish(code: StopCode, reason: str) -> SolverResult:
        return SolverResult(
            current, value, guard.completed_updates,
            code in (StopCode.EXACT_ZERO, StopCode.TOLERANCE), code, reason,
            tuple(trace), trace[-1].error if trace else None,
            residual_quality(value, tolerance),
        )

    def evaluate(callable_: RealFunction, x: float) -> float:
        guard.before_evaluation()
        return finite_real_input(callable_(x))

    try:
        current = finite_real_input(x0)
        value = evaluate(function, current)
        if value == 0:
            return finish(StopCode.EXACT_ZERO, _STOP_REASONS[StopCode.EXACT_ZERO])
        while True:
            guard.before_update()
            slope = evaluate(derivative, current)
            if abs(slope) <= NEWTON_DERIVATIVE_ABSOLUTE_FLOOR:
                return finish(StopCode.ZERO_DERIVATIVE, "The symbolic derivative is zero or too close to zero for a safe update.")
            candidate = current - value / slope
            error = abs(candidate - current)
            if not isfinite(candidate) or not isfinite(error):
                return finish(StopCode.INVALID_UPDATE, "The Newton update did not produce a finite real step.")
            candidate_value = evaluate(function, candidate)
            code = guard.record_update(current, candidate, candidate_value, tolerance)
            trace.append(NewtonStep(
                guard.completed_updates - 1, current, value, slope, candidate,
                error, error < tolerance,
            ))
            current, value = candidate, candidate_value
            if code is not None:
                return finish(code, _STOP_REASONS[code])
    except NondifferentiableError as error:
        return finish(StopCode.NONDIFFERENTIABLE, error.reason)
    except UnsupportedDerivativeError as error:
        return finish(StopCode.UNSUPPORTED_DERIVATIVE, error.reason)
    except DerivativeDomainError as error:
        return finish(StopCode.DERIVATIVE_DOMAIN_ERROR, error.reason)
    except ExpressionDomainError as error:
        return finish(StopCode.DOMAIN_ERROR, error.reason)
    except ExpressionResourceError as error:
        return finish(StopCode.RESOURCE_EXHAUSTION, error.reason)
    except NumericalAbort as error:
        return finish(error.code, error.reason)
