# Export the Flask application for Vercel and launch it locally with python main.py.
from app import create_app


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
