import os

from dotenv import load_dotenv
from flask import Flask

from utils.errors import register_error_handlers
from utils.responses import success_response


def create_app():
    """Application factory used by Flask and by future test suites."""
    load_dotenv()

    app = Flask(__name__)
    app.config["JSON_SORT_KEYS"] = False

    register_error_handlers(app)

    from routes.navigation_routes import navigation_bp

    app.register_blueprint(navigation_bp)

    @app.get("/")
    def index():
        return success_response(
            {
                "service": "Dex Route API",
                "version": "1.0.0",
                "description": "API de rotas para capacete inteligente com instrucoes simples para ESP32.",
                "endpoints": {
                    "health": "GET /health",
                    "create_route": "POST /route",
                    "current_instruction": "GET /instructions",
                    "update_location": "POST /location",
                },
            },
            message="Bem-vindo a Dex Route API",
        )

    @app.get("/health")
    def health_check():
        return success_response(
            {
                "service": "Dex Route API",
                "status": "online",
            },
            message="API operacional",
        )

    return app


app = create_app()


if __name__ == "__main__":
    host = os.getenv("FLASK_RUN_HOST", "0.0.0.0")
    port = int(os.getenv("FLASK_RUN_PORT", "5000"))
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"

    app.run(host=host, port=port, debug=debug)
