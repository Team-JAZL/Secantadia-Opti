# Viewport sampling HTTP boundary; all mathematics stays in services.
from flask import Blueprint, jsonify

from app.math_engine.errors import ExpressionError
from app.routes.json_errors import ApiRequestError, invalid_request, read_json_body
from app.services.sampling_service import SamplingRequestError, parse_sample_request, sample_viewport


expressions = Blueprint("expressions", __name__)


# Adapt the sampling HTTP request to the viewport sampling service.
@expressions.post("/api/sample")
def sample():
    try:
        return jsonify(sample_viewport(parse_sample_request(read_json_body())))
    except (ApiRequestError, SamplingRequestError, ExpressionError) as error:
        return invalid_request(error)
