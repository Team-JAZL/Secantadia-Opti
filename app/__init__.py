# Create and configure the Flask application and its HTTP boundaries.
from flask import Flask, render_template

from app.json_provider import FiniteJSONProvider
from app.math_engine.numerical_guards import REQUEST_BODY_BYTE_CEILING
from app.routes.expressions import expressions
from app.routes.json_errors import register_api_error_handlers
from app.routes.solver import solver


# Create Flask and register the page, JSON policy and API routes.
def create_app():
    app = Flask(__name__)
    app.json = FiniteJSONProvider(app)
    app.config["MAX_CONTENT_LENGTH"] = REQUEST_BODY_BYTE_CEILING
    register_api_error_handlers(app)
    app.register_blueprint(expressions)
    app.register_blueprint(solver)

    # Render the root workspace template.
    @app.get("/")
    def index():
        return render_template("index.html")

    return app
