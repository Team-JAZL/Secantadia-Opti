# Thin HTTP adapter for a single committed calculation and its initial points.
from flask import Blueprint, jsonify

from app.math_engine.errors import ExpressionError
from app.routes.json_errors import ApiRequestError, invalid_request, read_json_body
from app.services.calculation_service import calculate
from app.services.solver_service import SolverRequestError


solver = Blueprint("solver", __name__)


# Adapt the solver HTTP request to the calculation service.
@solver.post("/api/solve")
def solve():
    try:
        return jsonify(calculate(read_json_body()))
    except (ApiRequestError, SolverRequestError, ExpressionError) as error:
        return invalid_request(error)
