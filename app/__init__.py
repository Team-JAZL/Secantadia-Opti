from flask import Flask, render_template

from app.routes.expressions import expressions
from app.routes.solver import solver


def create_app():
    app = Flask(__name__)
    app.register_blueprint(expressions)
    app.register_blueprint(solver)

    @app.get("/")
    def index():
        return render_template("index.html")

    return app
