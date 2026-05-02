import os
from typing import Dict

from models.location import Location
from models.state import NavigationState
from services.map_service import MapService
from utils.errors import APIError
from utils.geo import distance_to_route_m, haversine_distance_m
from utils.validators import parse_destination, parse_location


class NavigationService:
    """Coordinates route creation, location updates and ESP32 instructions."""

    def __init__(self, map_service: MapService):
        self.map_service = map_service
        self.state = NavigationState()
        self.step_radius_m = float(os.getenv("STEP_COMPLETION_RADIUS_M", "35"))
        self.destination_radius_m = float(os.getenv("DESTINATION_RADIUS_M", "45"))
        self.recalculation_distance_m = float(os.getenv("RECALCULATION_DISTANCE_M", "120"))

    def create_route(self, payload: Dict) -> Dict:
        origin = parse_location(payload.get("origin"), field_name="origin")
        destination = parse_destination(payload.get("destination"), origin=origin)

        route = self.map_service.calculate_route(origin, destination)
        self.state.set_route(route)
        self.state.current_location = origin

        return self._route_payload(route)

    def get_current_instruction(self) -> Dict:
        route = self._require_active_route()
        step = self.state.current_step(route)

        return {
            "route_id": route.route_id,
            "instruction": step.text,
            "action": step.action,
            "step_index": self.state.current_step_index,
            "total_steps": len(route.steps),
            "distance_m": step.distance_m,
            "duration_s": step.duration_s,
            "status": route.status,
            "recalculating": False,
        }

    def update_location(self, payload: Dict) -> Dict:
        location = parse_location(payload.get("location", payload), field_name="location")
        self.state.current_location = location

        if not self.state.active_route:
            return {
                "location": location.to_dict(),
                "route_active": False,
                "instruction": None,
                "action": None,
                "status": "waiting_for_route",
            }

        route = self.state.active_route

        if self._is_near_destination(location, route.destination):
            self.state.current_step_index = len(route.steps) - 1
            route.status = "arrived"
            current = self.state.current_step(route)
            return self._location_payload(location, current.text, current.action, recalculating=False)

        if self._is_far_from_route(location):
            old_destination = route.destination
            route.status = "recalculating"
            new_route = self.map_service.calculate_route(location, old_destination)
            self.state.set_route(new_route)
            self.state.current_location = location

            return self._location_payload(
                location,
                "recalculando rota",
                "recalculating",
                recalculating=True,
            )

        self._advance_step_if_needed(location)
        current = self.state.current_step(self.state.active_route)
        return self._location_payload(location, current.text, current.action, recalculating=False)

    def _advance_step_if_needed(self, location: Location) -> None:
        route = self._require_active_route()
        step = self.state.current_step(route)

        if not step.has_coordinates or self.state.current_step_index >= len(route.steps) - 1:
            return

        distance_to_step = haversine_distance_m(location.lat, location.lng, step.lat, step.lng)
        if distance_to_step <= self.step_radius_m:
            self.state.current_step_index += 1

    def _is_far_from_route(self, location: Location) -> bool:
        route = self._require_active_route()
        if not route.geometry:
            return False

        nearest_distance = distance_to_route_m(location.to_dict(), route.geometry)
        return nearest_distance > self.recalculation_distance_m

    def _is_near_destination(self, location: Location, destination: Location) -> bool:
        if not destination.has_coordinates:
            return False
        return haversine_distance_m(location.lat, location.lng, destination.lat, destination.lng) <= self.destination_radius_m

    def _require_active_route(self):
        if not self.state.active_route:
            raise APIError(
                message="Nenhuma rota ativa. Envie uma requisicao POST /route primeiro.",
                status_code=404,
                code="ROUTE_NOT_FOUND",
            )
        return self.state.active_route

    def _route_payload(self, route) -> Dict:
        current = self.state.current_step(route)
        return {
            "route_id": route.route_id,
            "provider": route.provider,
            "status": route.status,
            "origin": route.origin.to_dict(),
            "destination": route.destination.to_dict(),
            "distance_m": route.distance_m,
            "duration_s": route.duration_s,
            "total_steps": len(route.steps),
            "current_instruction": {
                "instruction": current.text,
                "action": current.action,
                "distance_m": current.distance_m,
                "duration_s": current.duration_s,
            },
            "steps": [step.to_dict() for step in route.steps],
        }

    def _location_payload(
        self,
        location: Location,
        instruction: str,
        action: str,
        recalculating: bool,
    ) -> Dict:
        route = self._require_active_route()
        return {
            "location": location.to_dict(),
            "route_active": True,
            "route_id": route.route_id,
            "instruction": instruction,
            "action": action,
            "step_index": self.state.current_step_index,
            "total_steps": len(route.steps),
            "status": route.status,
            "recalculating": recalculating,
        }


navigation_service = NavigationService(MapService())
