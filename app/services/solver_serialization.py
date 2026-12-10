# One finite, unrounded response contract for every root-finding method.
from dataclasses import asdict, fields
from decimal import Decimal
from math import isfinite

from app.math_engine.contracts import Method, NewtonStep, SecantStep, SolverResult, StopCode


_STEP_TYPES = {"secant": SecantStep, "newton": NewtonStep}
_LABELS = {
    "iteration": "Iteration", "xi": "xᵢ", "xi1": "xᵢ₊₁", "xi2": "xᵢ₊₂",
    "fxi": "f(xᵢ)", "fxi1": "f(xᵢ₊₁)", "dfxi": "f′(xᵢ)",
}
_ERROR_LABELS = {"secant": "|xᵢ₊₂ − xᵢ₊₁|", "newton": "|xᵢ₊₁ − xᵢ|"}


# Format the submitted numeric tolerance for the table heading.
def _tolerance_label(value: float) -> str:
    if 1e-6 <= value < 1e21:
        text = format(Decimal(str(value)), "f")
        return text.rstrip("0").rstrip(".") if "." in text else text
    mantissa, exponent = str(value).lower().split("e")
    sign = "+" if int(exponent) >= 0 else ""
    return f"{mantissa.removesuffix('.0')}e{sign}{int(exponent)}"


# Build the exact method columns with a calculation-specific tolerance label.
def iteration_columns(method: Method, tolerance: float) -> list[dict]:
    columns = []
    for field in fields(_STEP_TYPES[method]):
        key = field.name
        column = {"key": key, "label": _LABELS.get(key, "")}
        if key == "error":
            name = "Secant" if method == "secant" else "Newton–Raphson"
            column.update(label=_ERROR_LABELS[method], title=f"Absolute change from the previous estimate to the new {name} estimate")
        elif key == "withinTolerance":
            label = _tolerance_label(tolerance)
            column.update(label=label, title=f"TRUE when the absolute step is less than or equal to the tolerance {label}")
        columns.append(column)
    return columns


# Preserve the typed trace's original keys, precision and completed rows.
def serialize_iteration_rows(result: SolverResult) -> list[dict]:
    return [asdict(step) for step in result.trace]


# Require a finite numeric value at the serialization boundary.
def _finite_number(value):
    return type(value) in (int, float) and isfinite(value)


# Fail before HTTP serialization if an internal result violates its shape.
def validate_solver_response(data: dict, method: Method) -> None:
    if not _finite_number(data["computationTimeMs"]) or data["computationTimeMs"] < 0:
        raise ValueError("Computation time must be finite, nonnegative milliseconds.")
    if type(data["converged"]) is not bool or data["converged"] != (data["stopCode"] in (StopCode.EXACT_ZERO, StopCode.TOLERANCE)):
        raise ValueError("Only an exact zero or a step within tolerance may claim convergence.")
    if not isinstance(data["stoppingReason"], str) or data["stopCode"] not in {code.value for code in StopCode}:
        raise ValueError("A result requires a structured stopping reason.")
    for key in ("root", "functionValue", "absoluteStep"):
        if data[key] is not None and not _finite_number(data[key]):
            raise ValueError(f"{key} must be finite or unavailable.")
    if data["root"] is None and data["functionValue"] is not None:
        raise ValueError("A function value requires an estimate.")
    if data["converged"] and (data["root"] is None or data["functionValue"] is None):
        raise ValueError("Convergence requires an evaluated estimate.")
    if type(data["iterations"]) is not int or data["iterations"] < 0 or data["iterations"] != len(data["rows"]):
        raise ValueError("The iteration count must equal the completed row count.")
    keys = [column["key"] for column in data["columns"]]
    if keys != [field.name for field in fields(_STEP_TYPES[method])]:
        raise ValueError("Columns must match the method's trace schema.")
    for index, row in enumerate(data["rows"]):
        if list(row) != keys or type(row["iteration"]) is not int or row["iteration"] != index:
            raise ValueError("Trace rows must be complete and consecutively numbered.")
        if type(row["withinTolerance"]) is not bool or row["error"] < 0:
            raise ValueError("Each row requires an absolute step and a tolerance boolean.")
        if any(not _finite_number(row[key]) for key in keys if key != "withinTolerance"):
            raise ValueError("Trace numbers must be finite.")
    if data["rows"]:
        last = data["rows"][-1]
        if data["root"] != last["xi2" if method == "secant" else "xi1"] or data["absoluteStep"] != last["error"]:
            raise ValueError("The terminal estimate and step must match the completed trace.")
    elif data["absoluteStep"] is not None:
        raise ValueError("A calculation without updates has no absolute step.")
    for point in data["initialPoints"]:
        if point["role"] not in ("x0", "x1") or not all(_finite_number(point[key]) for key in ("x", "y")):
            raise ValueError("Initial points must have finite evaluated coordinates.")
    quality = data["residualQuality"]
    residual = quality["absolute_residual"]
    if residual is not None and (not _finite_number(residual) or residual < 0):
        raise ValueError("The residual diagnostic must be finite and nonnegative.")
    if quality["below_tolerance"] is not None and type(quality["below_tolerance"]) is not bool:
        raise ValueError("The residual assessment must be a boolean or unavailable.")
    for key in ("reference_scale", "relative_residual"):
        if quality[key] is not None and (not _finite_number(quality[key]) or quality[key] < 0):
            raise ValueError("Residual scale diagnostics must be finite and nonnegative or unavailable.")
    if quality["satisfactory"] is not None and type(quality["satisfactory"]) is not bool:
        raise ValueError("The scale-aware residual assessment must be a boolean or unavailable.")
    if type(data["residualWarning"]) is not bool or data["residualWarning"] != (quality["satisfactory"] is False):
        raise ValueError("The residual warning must agree with the residual assessment.")


# Serialize one finite result, its unrounded trace and evaluated initial points.
def serialize_solver_result(result: SolverResult, *, method: Method, tolerance: float,
                            initial_points: list[dict], computation_time_ms: float) -> dict:
    data = {
        "computationTimeMs": computation_time_ms,
        "root": result.approximation,
        "functionValue": result.function_value,
        "iterations": result.updates,
        "converged": result.converged,
        "stopCode": result.stop_code.value,
        "stoppingReason": result.reason,
        "absoluteStep": result.terminal_step,
        "residualWarning": result.residual_quality.satisfactory is False,
        "residualQuality": asdict(result.residual_quality),
        "columns": iteration_columns(method, tolerance),
        "rows": serialize_iteration_rows(result),
        "initialPoints": initial_points,
    }
    validate_solver_response(data, method)
    return data
