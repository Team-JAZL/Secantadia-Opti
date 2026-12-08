"""Internal workload policy and shared stopping checks, never request settings.

Parsers check length before parsing and bound their tree by token/node count
and depth before evaluation/differentiation. Samplers cap points and charge
every function evaluation. Method loops charge work before doing it and record
only completed, finite updates. A protective abort never means convergence.
"""
from collections import deque
from math import isfinite
from sys import float_info

from .contracts import ResidualQuality, StopCode
from .errors import ExpressionDomainError, ExpressionUnderflowError


EMERGENCY_UPDATE_CEILING = 10_000
FUNCTION_EVALUATION_CEILING = 40_002
EXPRESSION_LENGTH_CEILING = 512
EXPRESSION_TOKEN_CEILING = 256
EXPRESSION_NODE_CEILING = 256
EXPRESSION_DEPTH_CEILING = 32
SAMPLING_POINT_CEILING = 1_001
REQUEST_BODY_BYTE_CEILING = 16 * 1024
CYCLE_HISTORY_SIZE = 32
# Relative to the two function values, independent of their units or tolerance.
SECANT_DENOMINATOR_RELATIVE_FLOOR = 8 * float_info.epsilon
# Diagnostic only: require residual reduction relative to the initial f scale.
# This is independent of step tolerance and invariant under equation scaling,
# within representable arithmetic. It is not a root or conditioning proof.
RESIDUAL_RELATIVE_WARNING_THRESHOLD = float_info.epsilon ** 0.5

_STOP_REASONS = {
    StopCode.EXACT_ZERO: "The function evaluated to exactly zero in floating-point arithmetic; this is not proof of a mathematical root.",
    StopCode.TOLERANCE: "The absolute step is strictly below tolerance.",
    StopCode.STAGNATION: "The approximation stopped changing while the function remained nonzero.",
    StopCode.CYCLE: "The approximations entered a repeated cycle.",
}
_FAILURE_GUIDANCE = {
    StopCode.STAGNATION: "Try different initial guesses or a tolerance feasible at this floating-point scale.",
    StopCode.CYCLE: "Try different initial guesses and inspect the function near the repeated estimates.",
    StopCode.ZERO_DENOMINATOR: "Choose initial guesses with distinct function values.",
    StopCode.ZERO_DERIVATIVE: "Choose a different initial guess with a nonzero derivative, or use Secant.",
    StopCode.DOMAIN_ERROR: "Inspect the function domain and choose valid initial guesses.",
    StopCode.DERIVATIVE_DOMAIN_ERROR: "Inspect the derivative domain or use Secant with valid guesses.",
    StopCode.NONDIFFERENTIABLE: "Choose a differentiable initial point or use Secant.",
    StopCode.UNSUPPORTED_DERIVATIVE: "Use Secant or an expression with a supported real derivative.",
    StopCode.INVALID_UPDATE: "Inspect the function scale and domain, and try different guesses or a feasible tolerance.",
    StopCode.SAFETY_LIMIT: "The internal safety policy aborted the calculation; convergence was not established. Try different guesses or simplify the expression.",
}


class NumericalAbort(RuntimeError):
    def __init__(self, code: StopCode, reason: str):
        super().__init__(reason)
        self.code = code
        self.reason = reason


def finite_real_input(x: float, *, label: str = "x") -> float:
    """Reject coercible strings, bools, complex values and nonfinite/huge inputs."""
    try:
        value = float(x) if type(x) in (int, float) else float("nan")
    except OverflowError:
        value = float("nan")
    if not isfinite(value):
        raise ExpressionDomainError(f"{label} must be a finite real number.")
    return value


def finite_real_result(value: float, *, reject_zero: bool = False) -> float:
    if not isfinite(value):
        raise ExpressionDomainError("The expression produced a nonfinite result; use a smaller input or expression.")
    if reject_zero and value == 0:
        raise ExpressionUnderflowError("A nonzero expression value underflowed to zero; an exact root cannot be established.")
    return value


def secant_denominator(scaled0: float, scaled1: float) -> float:
    """Check power-of-two-scaled f values without an absolute magnitude cutoff."""
    denominator = scaled1 - scaled0
    if abs(denominator) <= SECANT_DENOMINATOR_RELATIVE_FLOOR * max(abs(scaled0), abs(scaled1)):
        raise NumericalAbort(
            StopCode.ZERO_DENOMINATOR,
            "The function values are equal or too close relative to their scale for a reliable secant denominator.",
        )
    return denominator


def require_nonzero_derivative(slope: float) -> None:
    if slope == 0:
        raise NumericalAbort(StopCode.ZERO_DERIVATIVE, "The symbolic derivative evaluated to zero at the current estimate.")


def stopping_reason(code: StopCode, detail: str | None = None, *, quality: ResidualQuality | None = None) -> str:
    reason = detail or _STOP_REASONS.get(code, "The calculation stopped before convergence was established.")
    guidance = _FAILURE_GUIDANCE.get(code)
    if guidance:
        reason += f" {guidance}"
    if code == StopCode.TOLERANCE and quality is not None and quality.satisfactory is False:
        reason += " The residual remains large relative to the initial function values; a small step does not establish a root."
    return reason


def validate_tolerance(tolerance: float) -> None:
    try:
        valid = type(tolerance) in (int, float) and isfinite(tolerance) and tolerance > 0
    except OverflowError:
        valid = False
    if not valid:
        raise ValueError("Tolerance must be a positive finite number.")


def residual_quality(function_value: float | None, tolerance: float, *, reference_scale: float | None = None) -> ResidualQuality:
    """Compare |f| with initial f magnitudes, independently of step stopping.

    The reference is max(|f(x0)|, |f(x1)|) for Secant or |f(x0)| for Newton.
    Warn unless |f| / reference < sqrt(machine epsilon), except evaluated zero.
    Missing scales leave the assessment unavailable. An overflowing diagnostic
    ratio is null and unsatisfactory, keeping every serialized value finite.
    below_tolerance is the legacy raw comparison, never the warning policy.
    """
    validate_tolerance(tolerance)
    if function_value is None or not isfinite(function_value):
        return ResidualQuality(None, None)
    absolute = abs(function_value)
    below_tolerance = absolute < tolerance
    if reference_scale is None:
        return ResidualQuality(absolute, below_tolerance)
    scale = finite_real_input(reference_scale, label="Residual reference scale")
    if scale < 0:
        raise ValueError("Residual reference scale cannot be negative.")
    relative = absolute / scale if scale else (0.0 if absolute == 0 else float("inf"))
    satisfactory = relative < RESIDUAL_RELATIVE_WARNING_THRESHOLD
    return ResidualQuality(absolute, below_tolerance, scale, relative if isfinite(relative) else None, satisfactory)


class SolveGuard:
    """Per-solve bounded bookkeeping; create a fresh instance for every solve.

    The underscored ceiling injection is for small isolated tests only. Services
    and HTTP inputs must always use the fixed production policy.
    """
    def __init__(self, *, _test_update_ceiling: int | None = None):
        ceiling = EMERGENCY_UPDATE_CEILING if _test_update_ceiling is None else _test_update_ceiling
        if type(ceiling) is not int or not 0 < ceiling <= EMERGENCY_UPDATE_CEILING:
            raise ValueError("Test ceiling must be a positive integer within the internal policy.")
        self._ceiling = ceiling
        self.completed_updates = 0
        self.evaluations = 0
        self._recent = deque(maxlen=CYCLE_HISTORY_SIZE)

    def before_update(self) -> None:
        if self.completed_updates >= self._ceiling:
            raise NumericalAbort(StopCode.SAFETY_LIMIT, "Internal emergency update ceiling reached.")

    def before_evaluation(self) -> None:
        if self.evaluations >= FUNCTION_EVALUATION_CEILING:
            raise NumericalAbort(StopCode.SAFETY_LIMIT, "Internal function-evaluation budget exhausted.")
        self.evaluations += 1

    def remember_estimate(self, estimate: float) -> None:
        """Seed cycle history without inventing an update or a trace row."""
        self._recent.append(estimate)

    def record_update(self, previous: float, candidate: float, function_value: float, tolerance: float) -> StopCode | None:
        """Classify a completed update without rounding or running a recurrence.

        Invalid updates are not counted. A zero step with a nonzero function
        value is stagnation even though zero is below a positive tolerance.
        Recent repeated estimates are cycles. Exact evaluated zeros may end
        early; residual quality alone never establishes convergence.
        """
        validate_tolerance(tolerance)
        self.before_update()
        if not all(isfinite(value) for value in (previous, candidate, function_value)) or not isfinite(abs(candidate - previous)):
            raise NumericalAbort(StopCode.INVALID_UPDATE, "The attempted update did not produce finite real values.")
        self.completed_updates += 1
        if function_value == 0:
            code = StopCode.EXACT_ZERO
        elif candidate == previous:
            code = StopCode.STAGNATION
        elif abs(candidate - previous) < tolerance:
            code = StopCode.TOLERANCE
        elif candidate in self._recent:
            code = StopCode.CYCLE
        else:
            code = None
        self._recent.append(previous)
        return code
