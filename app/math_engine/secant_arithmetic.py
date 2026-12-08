"""Scale-aware Secant arithmetic, with no evaluation or stopping decisions."""
from math import frexp, isfinite, ldexp

from .contracts import StopCode
from .numerical_guards import NumericalAbort, SECANT_DENOMINATOR_RELATIVE_FLOOR


def secant_candidate(x0: float, x1: float, f0: float, f1: float) -> float:
    """Compute the ordinary secant intercept using the smaller-residual anchor.

    Power-of-two scaling avoids overflowing f1-f0 or the step's intermediate
    product. Keeping mantissas and exponents separate also avoids losing a tiny
    function value before it is multiplied by a large distance. This changes
    only floating-point evaluation order, never the mathematical recurrence.
    Inputs are finite, distinct estimates with nonzero, already cached values.
    """
    function_exponent = max(frexp(f0)[1], frexp(f1)[1])
    scaled0 = ldexp(f0, -function_exponent)
    scaled1 = ldexp(f1, -function_exponent)
    denominator = scaled1 - scaled0
    if abs(denominator) <= SECANT_DENOMINATOR_RELATIVE_FLOOR * max(abs(scaled0), abs(scaled1)):
        raise NumericalAbort(
            StopCode.ZERO_DENOMINATOR,
            "The function values are equal or too close relative to their scale for a reliable secant denominator.",
        )

    distance = x1 - x0
    if isfinite(distance):
        distance_mantissa, distance_exponent = frexp(distance)
    else:
        # A distance may overflow even when its resulting intercept is finite.
        exponent = max(frexp(x0)[1], frexp(x1)[1])
        distance_mantissa, distance_exponent = frexp(ldexp(x1, -exponent) - ldexp(x0, -exponent))
        distance_exponent += exponent

    anchor, anchor_value = (x0, f0) if abs(f0) < abs(f1) else (x1, f1)
    value_mantissa, value_exponent = frexp(anchor_value)
    denominator_mantissa, denominator_exponent = frexp(denominator)
    step_mantissa = value_mantissa * distance_mantissa / denominator_mantissa
    step_exponent = value_exponent + distance_exponent - function_exponent - denominator_exponent
    anchor_mantissa, anchor_exponent = frexp(anchor)
    common_exponent = max(anchor_exponent, step_exponent) if anchor else step_exponent
    scaled_candidate = (
        ldexp(anchor_mantissa, anchor_exponent - common_exponent)
        - ldexp(step_mantissa, step_exponent - common_exponent)
    )
    try:
        candidate = ldexp(scaled_candidate, common_exponent)
    except OverflowError as error:
        raise NumericalAbort(StopCode.INVALID_UPDATE, "The secant candidate overflowed finite real arithmetic.") from error
    if not isfinite(candidate) or (candidate == 0 and scaled_candidate != 0):
        raise NumericalAbort(StopCode.INVALID_UPDATE, "The secant candidate overflowed or underflowed finite real arithmetic.")
    return candidate
