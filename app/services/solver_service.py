"""Public input boundary and compile-once root-finding orchestration.

No solver HTTP route is connected in this phase. Future routes must call
parse_solve_request and translate SolverRequestError into a JSON HTTP 400.
"""
from dataclasses import dataclass
from math import isfinite

from app.math_engine.contracts import Method, SolverResult
from app.math_engine.numerical_guards import EXPRESSION_LENGTH_CEILING
from app.services.expression_service import prepare_derivative, prepare_expression
from methods.newton_raphson import solve_newton as newton_recurrence
from methods.secant import solve_secant as secant_recurrence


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


def solve_newton(request: SolveRequest) -> SolverResult:
    """Use the shared expression service and prepare d/dx on the first update.

    The lazy callable preserves exact-root termination even when differentiation
    would be unsupported or exceed its resource policy. No HTTP/UI is enabled.
    """
    if request.method != "newton":
        raise SolverRequestError("A Newton solve requires method=newton.", field="method")
    expression = prepare_expression(request.expression)
    derivative = None

    def evaluate_derivative(x: float) -> float:
        nonlocal derivative
        if derivative is None:
            derivative = prepare_derivative(expression)
        return derivative(x)

    return newton_recurrence(expression, evaluate_derivative, x0=request.x0, tolerance=request.tolerance)


def solve_secant(request: SolveRequest) -> SolverResult:
    """Compile f once and reuse its checked evaluator; no derivative is needed."""
    if request.method != "secant":
        raise SolverRequestError("A Secant solve requires method=secant.", field="method")
    expression = prepare_expression(request.expression)
    return secant_recurrence(expression, x0=request.x0, x1=request.x1, tolerance=request.tolerance)
