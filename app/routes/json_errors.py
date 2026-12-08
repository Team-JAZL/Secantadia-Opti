"""Consistent JSON translation for validated service failures."""
from flask import jsonify


def invalid_request(error):
    body = {"error": error.reason, "code": error.code}
    for key in ("field", "position"):
        value = getattr(error, key, None)
        if value is not None:
            body[key] = value
    return jsonify(body), 400
