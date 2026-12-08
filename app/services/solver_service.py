"""Public input boundary; numerical orchestration will use the pure method files.

No route or solver is connected in this phase. Future routes must call
parse_solve_request and translate SolverRequestError into a JSON HTTP 400.
"""
from dataclasses import dataclass
from math import isfinite

from app.math_engine.contracts import Method
from app.math_engine.numerical_guards import EXPRESSION_LENGTH_CEILING


class SolverRequestError(ValueError):
    status_code = 400

    def __init__(self, reason: str, *, field: str | None = None):
        super().__init__(reason)
        self.code = "invalid_solver_request"
        self.reason = reason
        self.field = field


@dataclass(frozen=True)
class SolveRequest:
    expression: str
    method: Method
    x0: float
    tolerance: float
    x1: float | None = None


def _number(parameters: dict, field: str) -> float:
    raw = parameters.get(field)
    try:
        value = float(raw) if type(raw) in (int, float) else float("nan")
    except OverflowError:
        value = float("nan")
    if not isfinite(value):
        raise SolverRequestError(f"{field} must be a finite number.", field=field)
    if field == "tolerance" and value <= 0:
        raise SolverRequestError("Tolerance must be greater than zero.", field=field)
    return value


def _reject_extra_fields(data: dict, allowed: set[str]) -> None:
    if data.keys() - allowed:
        raise SolverRequestError(
            "Only expression, method-specific initial guesses and tolerance are accepted; "
            "client iteration limits and other extra parameters are not supported."
        )


def parse_solve_request(payload: object) -> SolveRequest:
    """Validate an allowlist, including direct/legacy clients; never pass budgets."""
    if not isinstance(payload, dict):
        raise SolverRequestError("The solver request must be a JSON object.")
    _reject_extra_fields(payload, {"expression", "method", "parameters"})
    method = payload.get("method")
    if method not in ("secant", "newton"):
        raise SolverRequestError("Choose secant or newton.", field="method")
    expression = payload.get("expression")
    if not isinstance(expression, str) or not expression.strip():
        raise SolverRequestError("Enter a function before calculating.", field="expression")
    if len(expression) > EXPRESSION_LENGTH_CEILING:
        raise SolverRequestError("The expression exceeds the internal workload policy.", field="expression")
    parameters = payload.get("parameters")
    if not isinstance(parameters, dict):
        raise SolverRequestError("Solver parameters must be a JSON object.", field="parameters")
    fields = {"x0", "tolerance", "x1"} if method == "secant" else {"x0", "tolerance"}
    _reject_extra_fields(parameters, fields)
    return SolveRequest(
        expression=expression, method=method, x0=_number(parameters, "x0"),
        tolerance=_number(parameters, "tolerance"),
        x1=_number(parameters, "x1") if method == "secant" else None,
    )
