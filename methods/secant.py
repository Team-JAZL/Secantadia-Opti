"""Pure Secant recurrence over a prepared real evaluator; no bracket or fallback."""
from math import isfinite

from app.math_engine.contracts import ResidualQuality, SecantStep, SolverResult, StopCode
from app.math_engine.errors import ExpressionDomainError, ExpressionResourceError, ExpressionUnderflowError
from app.math_engine.expression_evaluation import CompiledFunction
from app.math_engine.expressions import RealFunction
from app.math_engine.numerical_guards import (
    NumericalAbort, SolveGuard, finite_real_input, residual_quality,
    stopping_reason, validate_tolerance,
)
from app.math_engine.secant_arithmetic import secant_candidate


def solve_secant(function: RealFunction, *, x0: float, x1: float, tolerance: float) -> SolverResult:
    """Validate first, then evaluate x0 before x1; initial roots have zero rows.

    Each subsequent candidate is evaluated once. Only complete finite updates
    enter the trace; failed attempts preserve the last successfully evaluated
    estimate. Compiled functions report detectable underflow through their
    checked evaluation path. Other callables must report their own underflow;
    a bare floating-point zero contains no information about its origin.
    """
    try:
        validate_tolerance(tolerance)
        previous, current_input = finite_real_input(x0), finite_real_input(x1)
        tolerance = float(tolerance)
    except (ValueError, TypeError) as error:
        return SolverResult(None, None, 0, False, StopCode.INVALID_INPUT, str(error), (), None, ResidualQuality(None, None))

    guard = SolveGuard()
    trace: list[SecantStep] = []
    current, value = None, None
    reference_scale = None
    evaluator = function.evaluate_for_solver if isinstance(function, CompiledFunction) else function

    def finish(code: StopCode, reason: str | None = None) -> SolverResult:
        quality = residual_quality(value, tolerance, reference_scale=reference_scale)
        reason = stopping_reason(code, reason, quality=quality)
        return SolverResult(
            current, value, guard.completed_updates,
            code in (StopCode.EXACT_ZERO, StopCode.TOLERANCE), code, reason,
            tuple(trace), trace[-1].error if trace else None, quality,
        )

    def evaluate(x: float) -> float:
        guard.before_evaluation()
        try:
            return finite_real_input(evaluator(x), label="Function value")
        except (OverflowError, ZeroDivisionError) as error:
            raise NumericalAbort(StopCode.INVALID_UPDATE, "Function evaluation failed finite real arithmetic.") from error

    try:
        previous_value = evaluate(previous)
        current, value = previous, previous_value
        reference_scale = abs(value)
        if value == 0:
            return finish(StopCode.EXACT_ZERO)
        current_value = evaluate(current_input)
        current, value = current_input, current_value
        reference_scale = max(reference_scale, abs(value))
        if value == 0:
            return finish(StopCode.EXACT_ZERO)
        if previous == current:
            return finish(StopCode.INVALID_INPUT, "Distinct initial guesses are required unless an initial guess evaluates to zero.")
        guard.remember_estimate(previous)

        while True:
            guard.before_update()
            candidate = secant_candidate(previous, current, previous_value, value)
            candidate_value = evaluate(candidate)
            error = abs(candidate - current)
            if not isfinite(error):
                return finish(StopCode.INVALID_UPDATE, "The absolute secant step is nonfinite.")
            code = guard.record_update(current, candidate, candidate_value, tolerance)
            trace.append(SecantStep(
                len(trace), previous, current, previous_value, value, candidate,
                error, error < tolerance,
            ))
            previous, previous_value = current, value
            current, value = candidate, candidate_value
            if code is not None:
                return finish(code)
    except ExpressionUnderflowError as error:
        return finish(StopCode.INVALID_UPDATE, error.reason)
    except ExpressionDomainError as error:
        return finish(StopCode.DOMAIN_ERROR, error.reason)
    except ExpressionResourceError as error:
        return finish(StopCode.SAFETY_LIMIT, error.reason)
    except NumericalAbort as error:
        return finish(error.code, error.reason)
