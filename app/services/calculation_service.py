"""Translate one unrounded solver snapshot for the workspace and graph."""
from dataclasses import asdict

from app.services.solver_service import parse_solve_request, serialize_iteration_rows, solve_with_initial_points


def calculate(payload: object) -> dict:
    request = parse_solve_request(payload)
    result, initial_points = solve_with_initial_points(request)
    return {
        "root": result.approximation,
        "functionValue": result.function_value,
        "iterations": result.updates,
        "converged": result.converged,
        "stopCode": result.stop_code.value,
        "stoppingReason": result.reason,
        "residualQuality": asdict(result.residual_quality),
        "rows": serialize_iteration_rows(result),
        "initialPoints": initial_points,
    }
