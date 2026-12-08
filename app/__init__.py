from flask import Flask, render_template

from app.json_provider import FiniteJSONProvider
from app.math_engine.numerical_guards import REQUEST_BODY_BYTE_CEILING
from app.routes.expressions import expressions
from app.routes.json_errors import register_api_error_handlers
from app.routes.solver import solver


def create_app():
    app = Flask(__name__)
    app.json = FiniteJSONProvider(app)
    # Includes escaped Unicode expressions while bounding JSON parsing work.
    app.config["MAX_CONTENT_LENGTH"] = REQUEST_BODY_BYTE_CEILING
    register_api_error_handlers(app)
    app.register_blueprint(expressions)
    app.register_blueprint(solver)

    @app.get("/")
    def index():
        return render_template("index.html")

    return app
