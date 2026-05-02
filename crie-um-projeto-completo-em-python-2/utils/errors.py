from flask import jsonify


class APIError(Exception):
    def __init__(self, message, status_code=400, code="BAD_REQUEST", details=None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code
        self.details = details or {}


def register_error_handlers(app):
    @app.errorhandler(APIError)
    def handle_api_error(error):
        response = {
            "success": False,
            "error": {
                "code": error.code,
                "message": error.message,
                "details": error.details,
            },
        }
        return jsonify(response), error.status_code

    @app.errorhandler(404)
    def handle_not_found(error):
        response = {
            "success": False,
            "error": {
                "code": "NOT_FOUND",
                "message": "Endpoint nao encontrado.",
                "details": {},
            },
        }
        return jsonify(response), 404

    @app.errorhandler(500)
    def handle_internal_error(error):
        response = {
            "success": False,
            "error": {
                "code": "INTERNAL_SERVER_ERROR",
                "message": "Erro interno inesperado.",
                "details": {},
            },
        }
        return jsonify(response), 500
