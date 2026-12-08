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


EMERGENCY_UPDATE_CEILING = 10_000
FUNCTION_EVALUATION_CEILING = 40_002
EXPRESSION_LENGTH_CEILING = 512
EXPRESSION_TOKEN_CEILING = 256
EXPRESSION_NODE_CEILING = 256
EXPRESSION_DEPTH_CEILING = 32
SAMPLING_POINT_CEILING = 1_001
CYCLE_HISTORY_SIZE = 32
# Protective absolute floor; this is not a convergence tolerance or UI input.
NEWTON_DERIVATIVE_ABSOLUTE_FLOOR = 1e-14
# Relative to the two function values, independent of their units or tolerance.
SECANT_DENOMINATOR_RELATIVE_FLOOR = 8 * float_info.epsilon


class NumericalAbort(RuntimeError):
    def __init__(self, code: StopCode, reason: str):
        super().__init__(reason)
        self.code = code
        self.reason = reason


def validate_tolerance(tolerance: float) -> None:
    try:
        valid = type(tolerance) in (int, float) and isfinite(tolerance) and tolerance > 0
    except OverflowError:
        valid = False
    if not valid:
        raise ValueError("Tolerance must be a positive finite number.")


def residual_quality(function_value: float | None, tolerance: float) -> ResidualQuality:
    validate_tolerance(tolerance)
    if function_value is None or not isfinite(function_value):
        return ResidualQuality(None, None)
    return ResidualQuality(abs(function_value), abs(function_value) < tolerance)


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
            raise NumericalAbort(StopCode.RESOURCE_EXHAUSTION, "Internal emergency update ceiling reached; convergence was not established.")

    def before_evaluation(self) -> None:
        if self.evaluations >= FUNCTION_EVALUATION_CEILING:
            raise NumericalAbort(StopCode.RESOURCE_EXHAUSTION, "Internal function-evaluation budget exhausted.")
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
