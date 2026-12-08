"""Public input boundary and compile-once root-finding orchestration."""
from dataclasses import asdict, dataclass
from math import isfinite

from app.math_engine.contracts import Method, SolverResult
from app.math_engine.errors import ExpressionDomainError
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


def serialize_iteration_rows(result: SolverResult) -> list[dict]:
    """Bind completed records to the existing table keys without recomputation.

    The typed steps already use the presentation keys. Preserve their raw
    precision and any internal fields; visible columns are selected by the
    frontend's method-config.js rather than inferred from these dictionaries.
    """
    return [asdict(step) for step in result.trace]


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
    would be unsupported or exceed its resource policy.
    """
    if request.method != "newton":
        raise SolverRequestError("A Newton solve requires method=newton.", field="method")
    return _solve_prepared(request, prepare_expression(request.expression))


def _solve_prepared(request, expression, function=None):
    function = expression if function is None else function
    if request.method == "secant":
        return secant_recurrence(function, x0=request.x0, x1=request.x1, tolerance=request.tolerance)
    derivative = None

    def evaluate_derivative(x: float) -> float:
        nonlocal derivative
        if derivative is None:
            derivative = prepare_derivative(expression)
        return derivative(x)

    return newton_recurrence(function, evaluate_derivative, x0=request.x0, tolerance=request.tolerance)


def solve_secant(request: SolveRequest) -> SolverResult:
    """Compile f once and reuse its checked evaluator; no derivative is needed."""
    if request.method != "secant":
        raise SolverRequestError("A Secant solve requires method=secant.", field="method")
    return _solve_prepared(request, prepare_expression(request.expression))


def solve_with_initial_points(request: SolveRequest) -> tuple[SolverResult, list[dict]]:
    """Record initial values from the same checked evaluations used by the solve.

    An exact x0 root can short-circuit Secant before x1 is visited. Evaluate that
    remaining initial point once for display, without running another solve.
    """
    expression = prepare_expression(request.expression)
    initial = {"x0": request.x0}
    if request.method == "secant":
        initial["x1"] = request.x1
    values = {}
    attempted = set()

    def evaluate(x):
        attempted.add(x)
        value = expression.evaluate_for_solver(x)
        if x in initial.values():
            values[x] = value
        return value

    result = _solve_prepared(request, expression, evaluate)
    for x in initial.values():
        if x not in attempted:
            try:
                evaluate(x)
            except ExpressionDomainError:
                pass  # Undefined initial points have no drawable coordinates.
    points = [{"x": x, "y": values[x], "role": role} for role, x in initial.items() if x in values]
    return result, points
