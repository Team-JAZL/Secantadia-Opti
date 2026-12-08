"""Pure Secant recurrence over a prepared real evaluator; no bracket or fallback."""
from math import isfinite

from app.math_engine.contracts import ResidualQuality, SecantStep, SolverResult, StopCode
from app.math_engine.errors import ExpressionDomainError, ExpressionResourceError, ExpressionUnderflowError
from app.math_engine.expression_evaluation import CompiledFunction, finite_real_input
from app.math_engine.expressions import RealFunction
from app.math_engine.numerical_guards import NumericalAbort, SolveGuard, residual_quality, validate_tolerance
from app.math_engine.secant_arithmetic import secant_candidate


_STOP_REASONS = {
    StopCode.EXACT_ZERO: "The function evaluated to exactly zero in floating-point arithmetic; this is not proof of a mathematical root.",
    StopCode.TOLERANCE: "The absolute step is strictly below tolerance.",
    StopCode.STAGNATION: "The approximation stopped changing while the function remained nonzero.",
    StopCode.CYCLE: "The approximations entered a repeated cycle.",
}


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
    evaluator = function.evaluate_for_solver if isinstance(function, CompiledFunction) else function

    def finish(code: StopCode, reason: str) -> SolverResult:
        quality = residual_quality(value, tolerance)
        if code == StopCode.TOLERANCE and quality.below_tolerance is False:
            reason += " The residual remains at or above tolerance; the small step may be misleading."
        return SolverResult(
            current, value, guard.completed_updates,
            code in (StopCode.EXACT_ZERO, StopCode.TOLERANCE), code, reason,
            tuple(trace), trace[-1].error if trace else None, quality,
        )

    def evaluate(x: float) -> float:
        guard.before_evaluation()
        try:
            return finite_real_input(evaluator(x))
        except (OverflowError, ZeroDivisionError) as error:
            raise NumericalAbort(StopCode.INVALID_UPDATE, "Function evaluation failed finite real arithmetic.") from error

    try:
        previous_value = evaluate(previous)
        current, value = previous, previous_value
        if value == 0:
            return finish(StopCode.EXACT_ZERO, _STOP_REASONS[StopCode.EXACT_ZERO])
        current_value = evaluate(current_input)
        current, value = current_input, current_value
        if value == 0:
            return finish(StopCode.EXACT_ZERO, _STOP_REASONS[StopCode.EXACT_ZERO])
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
                return finish(code, _STOP_REASONS[code])
    except ExpressionUnderflowError as error:
        return finish(StopCode.INVALID_UPDATE, error.reason)
    except ExpressionDomainError as error:
        return finish(StopCode.DOMAIN_ERROR, error.reason)
    except ExpressionResourceError as error:
        return finish(StopCode.RESOURCE_EXHAUSTION, error.reason)
    except NumericalAbort as error:
        return finish(error.code, error.reason)
