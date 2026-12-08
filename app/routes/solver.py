"""Thin HTTP adapter for a single committed calculation and its initial points."""
from flask import Blueprint, jsonify, request

from app.math_engine.errors import ExpressionError
from app.routes.json_errors import invalid_request
from app.services.calculation_service import calculate
from app.services.solver_service import SolverRequestError


solver = Blueprint("solver", __name__)


@solver.post("/api/solve")
def solve():
    try:
        return jsonify(calculate(request.get_json(silent=True)))
    except (SolverRequestError, ExpressionError) as error:
        return invalid_request(error)
