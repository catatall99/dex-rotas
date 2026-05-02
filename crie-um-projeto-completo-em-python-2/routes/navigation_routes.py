from flask import Blueprint

from services.navigation_service import navigation_service
from utils.responses import success_response
from utils.validators import require_json


navigation_bp = Blueprint("navigation", __name__)


@navigation_bp.post("/route")
def create_route():
    payload = require_json()
    route_data = navigation_service.create_route(payload)

    return success_response(
        route_data,
        message="Rota calculada com sucesso",
        status_code=201,
    )


@navigation_bp.get("/instructions")
def get_instruction():
    instruction = navigation_service.get_current_instruction()

    return success_response(
        instruction,
        message="Instrucao atual recuperada com sucesso",
    )


@navigation_bp.post("/location")
def update_location():
    payload = require_json()
    location_data = navigation_service.update_location(payload)

    return success_response(
        location_data,
        message="Localizacao atualizada com sucesso",
    )
