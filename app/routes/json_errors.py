# Consistent JSON translation for validated service failures.
from flask import jsonify, request
from werkzeug.exceptions import BadRequest, HTTPException


class ApiRequestError(ValueError):
    code = "invalid_json"
    status_code = 400

    # Initialize the instance and its validated dependencies.
    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


# Do not silently treat malformed JSON or the wrong media type as null.
def read_json_body():
    if not request.is_json:
        raise ApiRequestError("Send a JSON request with Content-Type: application/json.")
    try:
        return request.get_json()
    except (BadRequest, ValueError, RecursionError) as error:
        raise ApiRequestError("The request body must contain valid JSON with finite numbers.") from error


# Translate invalid request details into a structured JSON response.
def invalid_request(error):
    code = getattr(error.code, "value", error.code)
    body = {"error": error.reason, "code": code}
    if code.startswith("expression_"):
        body["field"] = "expression"
    for key in ("field", "position"):
        value = getattr(error, key, None)
        if value is not None:
            body[key] = value
    return jsonify(body), getattr(error, "status_code", 400)


# Install consistent JSON error responses for API HTTP failures.
def register_api_error_handlers(app):
    # Return structured API errors while retaining ordinary page HTTP behavior.
    @app.errorhandler(HTTPException)
    def api_http_error(error):
        if not request.path.startswith("/api/"):
            return error
        code = "request_too_large" if error.code == 413 else error.name.lower().replace(" ", "_")
        message = "The request body exceeds the size limit." if error.code == 413 else error.description
        response = error.get_response()
        response.data = app.json.dumps({"error": message, "code": code})
        response.content_type = "application/json"
        return response
