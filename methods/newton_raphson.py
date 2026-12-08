"""Pure Newton recurrence over prepared callables; no differentiation rules."""
from math import isfinite

from app.math_engine.contracts import NewtonStep, ResidualQuality, SolverResult, StopCode
from app.math_engine.errors import (
    DerivativeDomainError, ExpressionDomainError, ExpressionResourceError,
    ExpressionUnderflowError, NondifferentiableError, UnsupportedDerivativeError,
)
from app.math_engine.expression_evaluation import CompiledFunction, finite_real_input
from app.math_engine.expressions import RealFunction
from app.math_engine.numerical_guards import (
    NumericalAbort, SolveGuard, residual_quality, validate_tolerance,
)


_STOP_REASONS = {
    StopCode.EXACT_ZERO: "The function evaluated to exactly zero in floating-point arithmetic; this is not proof of a mathematical root.",
    StopCode.TOLERANCE: "The absolute step is strictly below tolerance.",
    StopCode.STAGNATION: "The approximation stopped changing while the function remained nonzero.",
    StopCode.CYCLE: "The approximations entered a repeated cycle.",
}


def solve_newton(function: RealFunction, derivative: RealFunction, *, x0: float, tolerance: float) -> SolverResult:
    """Evaluate f first; an exact root needs no derivative or completed update.

    Only finite updates with a valid candidate function value enter the trace.
    Failed attempts retain the last valid iterate and never claim convergence.
    Compiled functions reject detectable underflow; other callables must signal
    their own underflow, since a bare zero cannot identify its origin.
    """
    try:
        validate_tolerance(tolerance)
        initial = finite_real_input(x0)
        tolerance = float(tolerance)
    except (ValueError, TypeError) as error:
        return SolverResult(None, None, 0, False, StopCode.INVALID_INPUT, str(error), (), None, ResidualQuality(None, None))

    guard = SolveGuard()
    trace: list[NewtonStep] = []
    current, value = None, None
    evaluator = function.evaluate_for_solver if isinstance(function, CompiledFunction) else function

    def finish(code: StopCode, reason: str) -> SolverResult:
        quality = residual_quality(value, tolerance)
        if code == StopCode.TOLERANCE and quality.below_tolerance is False:
            reason += " The residual remains at or above tolerance; the small step may be misleading."
        return SolverResult(
            current, value, guard.completed_updates,
            code in (StopCode.EXACT_ZERO, StopCode.TOLERANCE), code, reason,
            tuple(trace), trace[-1].error if trace else None,
            quality,
        )

    def evaluate(x: float) -> float:
        guard.before_evaluation()
        try:
            return finite_real_input(evaluator(x))
        except (OverflowError, ZeroDivisionError) as error:
            raise NumericalAbort(StopCode.INVALID_UPDATE, "Function evaluation failed finite real arithmetic.") from error

    def evaluate_derivative(x: float) -> float:
        guard.before_evaluation()
        try:
            return finite_real_input(derivative(x))
        except ExpressionDomainError as error:
            raise DerivativeDomainError(f"The symbolic derivative is outside its finite real domain: {error.reason}") from error
        except (OverflowError, ZeroDivisionError) as error:
            raise DerivativeDomainError("The symbolic derivative failed finite real arithmetic.") from error

    try:
        current, value = initial, evaluate(initial)
        if value == 0:
            return finish(StopCode.EXACT_ZERO, _STOP_REASONS[StopCode.EXACT_ZERO])
        while True:
            guard.before_update()
            slope = evaluate_derivative(current)
            if slope == 0:
                return finish(StopCode.ZERO_DERIVATIVE, "The symbolic derivative evaluated to zero at the current estimate.")
            quotient = value / slope
            if not isfinite(quotient):
                return finish(StopCode.INVALID_UPDATE, "The Newton quotient is nonfinite.")
            candidate = current - quotient
            if not isfinite(candidate):
                return finish(StopCode.INVALID_UPDATE, "The Newton update did not produce a finite real estimate.")
            candidate_value = evaluate(candidate)
            error = abs(candidate - current)
            if not isfinite(error):
                return finish(StopCode.INVALID_UPDATE, "The absolute Newton step is nonfinite.")
            code = guard.record_update(current, candidate, candidate_value, tolerance)
            trace.append(NewtonStep(
                len(trace), current, value, slope, candidate,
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
    except ExpressionUnderflowError as error:
        return finish(StopCode.INVALID_UPDATE, error.reason)
    except ExpressionDomainError as error:
        return finish(StopCode.DOMAIN_ERROR, error.reason)
    except ExpressionResourceError as error:
        return finish(StopCode.RESOURCE_EXHAUSTION, error.reason)
    except NumericalAbort as error:
        return finish(error.code, error.reason)
