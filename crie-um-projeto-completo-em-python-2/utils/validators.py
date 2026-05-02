from typing import Any, Dict

from flask import request

from models.location import Location
from utils.errors import APIError


def require_json() -> Dict[str, Any]:
    if not request.is_json:
        raise APIError(
            message="O corpo da requisicao deve estar em JSON.",
            code="INVALID_CONTENT_TYPE",
            status_code=415,
        )

    payload = request.get_json(silent=True)
    if payload is None:
        raise APIError(
            message="JSON invalido ou vazio.",
            code="INVALID_JSON",
            status_code=400,
        )

    return payload


def parse_location(value: Any, field_name: str) -> Location:
    if not isinstance(value, dict):
        raise APIError(
            message=f"O campo '{field_name}' deve ser um objeto com lat/lng.",
            code="VALIDATION_ERROR",
            details={field_name: "Use {'lat': -23.55, 'lng': -46.63}."},
        )

    lat = value.get("lat", value.get("latitude"))
    lng = value.get("lng", value.get("longitude"))

    if lat is None or lng is None:
        raise APIError(
            message=f"O campo '{field_name}' precisa conter lat e lng.",
            code="VALIDATION_ERROR",
            details={field_name: "Campos obrigatorios: lat e lng."},
        )

    lat = _parse_float(lat, f"{field_name}.lat")
    lng = _parse_float(lng, f"{field_name}.lng")
    _validate_coordinate_range(lat, lng, field_name)

    return Location(lat=lat, lng=lng, label=value.get("label"))


def parse_destination(value: Any, origin: Location) -> Location:
    if isinstance(value, dict):
        return parse_location(value, field_name="destination")

    if isinstance(value, str) and value.strip():
        # Without geocoding, text destinations are supported by the simulator.
        return Location(lat=None, lng=None, label=value.strip())

    raise APIError(
        message="O campo 'destination' deve ser um objeto lat/lng ou uma string.",
        code="VALIDATION_ERROR",
        details={
            "destination": "Use {'lat': -23.56, 'lng': -46.64} ou 'Avenida Paulista'.",
            "origin": origin.to_dict(),
        },
    )


def _parse_float(value: Any, field_name: str) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        raise APIError(
            message=f"O campo '{field_name}' deve ser numerico.",
            code="VALIDATION_ERROR",
            details={field_name: value},
        )


def _validate_coordinate_range(lat: float, lng: float, field_name: str) -> None:
    if not -90 <= lat <= 90:
        raise APIError(
            message=f"Latitude invalida em '{field_name}'.",
            code="VALIDATION_ERROR",
            details={f"{field_name}.lat": "Informe um valor entre -90 e 90."},
        )

    if not -180 <= lng <= 180:
        raise APIError(
            message=f"Longitude invalida em '{field_name}'.",
            code="VALIDATION_ERROR",
            details={f"{field_name}.lng": "Informe um valor entre -180 e 180."},
        )
