"""Unrounded internal results, independent of Flask and presentation formatting."""
from dataclasses import dataclass
from enum import Enum
from math import isfinite
from typing import Literal, Protocol

from .expressions import RealFunction


Method = Literal["secant", "newton"]


class StopCode(str, Enum):
    INVALID_INPUT = "invalid_input"
    EXACT_ZERO = "exact_zero"
    TOLERANCE = "tolerance"
    DOMAIN_ERROR = "domain_error"
    STAGNATION = "stagnation"
    CYCLE = "cycle"
    SAFETY_LIMIT = "safety_limit"
    INVALID_UPDATE = "invalid_update"
    ZERO_DENOMINATOR = "zero_denominator"
    ZERO_DERIVATIVE = "zero_derivative"
    DERIVATIVE_DOMAIN_ERROR = "derivative_domain_error"
    NONDIFFERENTIABLE = "nondifferentiable"
    UNSUPPORTED_DERIVATIVE = "unsupported_derivative"


@dataclass(frozen=True)
class SecantStep:
    # Names intentionally match the existing spreadsheet table keys.
    iteration: int
    xi: float
    xi1: float
    fxi: float
    fxi1: float
    xi2: float
    error: float
    withinTolerance: bool


@dataclass(frozen=True)
class NewtonStep:
    iteration: int
    xi: float
    fxi: float
    dfxi: float
    xi1: float
    error: float
    withinTolerance: bool


@dataclass(frozen=True)
class ResidualQuality:
    """Diagnostic only; neither residual comparison decides convergence.

    below_tolerance retains the raw comparison for existing clients. The
    scale-aware assessment uses the initial function magnitudes instead.
    """
    absolute_residual: float | None
    below_tolerance: bool | None
    reference_scale: float | None = None
    relative_residual: float | None = None
    satisfactory: bool | None = None


@dataclass(frozen=True)
class SolverResult:
    approximation: float | None  # Last finite estimate, including after an abort.
    function_value: float | None  # Signed value at that estimate, when available.
    updates: int  # Completed updates, not attempted updates or row indices.
    converged: bool
    stop_code: StopCode
    reason: str
    trace: tuple[SecantStep | NewtonStep, ...]
    terminal_step: float | None
    residual_quality: ResidualQuality

    def __post_init__(self):
        for value in (self.approximation, self.function_value, self.terminal_step):
            if value is not None and not isfinite(value):
                raise ValueError("Result values must be finite or absent.")
        if self.approximation is None and self.function_value is not None:
            raise ValueError("A function value requires a finite approximation.")
        if type(self.updates) is not int or self.updates < 0 or self.updates != len(self.trace):
            raise ValueError("Completed update count must match the unrounded trace.")
        if self.terminal_step is not None and self.terminal_step < 0:
            raise ValueError("Terminal absolute step cannot be negative.")
        if self.converged != (self.stop_code in (StopCode.EXACT_ZERO, StopCode.TOLERANCE)):
            raise ValueError("Only an exact zero or strict step tolerance may claim convergence.")
        if self.stop_code == StopCode.EXACT_ZERO and self.function_value != 0:
            raise ValueError("Exact-zero termination requires an evaluated zero.")


class SecantSolver(Protocol):
    def __call__(self, function: RealFunction, *, x0: float, x1: float, tolerance: float) -> SolverResult:
        """Pure interface for methods/secant.py; reuse evaluated function values."""
        ...


class NewtonSolver(Protocol):
    def __call__(self, function: RealFunction, derivative: RealFunction, *, x0: float, tolerance: float) -> SolverResult:
        """Pure interface for methods/newton_raphson.py; prepare the derivative once."""
        ...
