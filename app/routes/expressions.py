"""Viewport sampling HTTP boundary; all mathematics stays in services."""
from flask import Blueprint, jsonify, request

from app.math_engine.errors import ExpressionError
from app.routes.json_errors import invalid_request
from app.services.sampling_service import SamplingRequestError, parse_sample_request, sample_viewport


expressions = Blueprint("expressions", __name__)


@expressions.post("/api/sample")
def sample():
    try:
        return jsonify(sample_viewport(parse_sample_request(request.get_json(silent=True))))
    except (SamplingRequestError, ExpressionError) as error:
        return invalid_request(error)
