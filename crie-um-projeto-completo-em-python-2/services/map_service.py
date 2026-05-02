import os
from typing import Dict, List, Optional

import requests

from models.location import Location
from models.route import Route, StepInstruction
from utils.geo import haversine_distance_m


class MapService:
    """Calculates routes through a map provider or a local simulator."""

    def __init__(self):
        self.provider = os.getenv("MAPS_PROVIDER", "simulation").lower()
        self.openrouteservice_key = os.getenv("OPENROUTESERVICE_API_KEY")
        self.allow_simulation = os.getenv("ENABLE_ROUTE_SIMULATION", "true").lower() == "true"
        self.timeout_seconds = int(os.getenv("MAPS_API_TIMEOUT_SECONDS", "8"))

    def calculate_route(self, origin: Location, destination: Location) -> Route:
        if self._can_use_openrouteservice(destination):
            try:
                return self._calculate_with_openrouteservice(origin, destination)
            except requests.RequestException as exc:
                if not self.allow_simulation:
                    raise
                print(f"[Dex Route API] Falha na API de mapas. Usando simulacao: {exc}")

        return self._simulate_route(origin, destination)

    def _can_use_openrouteservice(self, destination: Location) -> bool:
        return (
            self.provider == "openrouteservice"
            and bool(self.openrouteservice_key)
            and destination.has_coordinates
        )

    def _calculate_with_openrouteservice(self, origin: Location, destination: Location) -> Route:
        url = "https://api.openrouteservice.org/v2/directions/driving-car/geojson"
        headers = {
            "Authorization": self.openrouteservice_key,
            "Content-Type": "application/json",
        }
        body = {
            "coordinates": [
                [origin.lng, origin.lat],
                [destination.lng, destination.lat],
            ],
            "instructions": True,
            "language": "pt-br",
        }

        response = requests.post(
            url,
            headers=headers,
            json=body,
            timeout=self.timeout_seconds,
        )
        response.raise_for_status()

        return self._parse_openrouteservice_response(response.json(), origin, destination)

    def _parse_openrouteservice_response(
        self,
        payload: Dict,
        origin: Location,
        destination: Location,
    ) -> Route:
        feature = payload["features"][0]
        properties = feature["properties"]
        geometry = [
            {"lat": point[1], "lng": point[0]}
            for point in feature["geometry"]["coordinates"]
        ]

        segment = properties["segments"][0]
        raw_steps = segment.get("steps", [])
        steps = [
            StepInstruction(
                text=self._normalize_instruction(step.get("instruction", "siga em frente")),
                action=self._classify_action(step.get("instruction", "")),
                distance_m=round(step.get("distance", 0), 1),
                duration_s=round(step.get("duration", 0), 1),
                lat=geometry[min(step.get("way_points", [0])[0], len(geometry) - 1)]["lat"],
                lng=geometry[min(step.get("way_points", [0])[0], len(geometry) - 1)]["lng"],
            )
            for step in raw_steps
        ]

        if not steps or steps[-1].action != "destination_near":
            steps.append(
                StepInstruction(
                    text="destino próximo",
                    action="destination_near",
                    distance_m=0,
                    duration_s=0,
                    lat=destination.lat,
                    lng=destination.lng,
                )
            )

        return Route(
            origin=origin,
            destination=destination,
            provider="openrouteservice",
            distance_m=round(segment.get("distance", 0), 1),
            duration_s=round(segment.get("duration", 0), 1),
            geometry=geometry,
            steps=steps,
        )

    def _simulate_route(self, origin: Location, destination: Location) -> Route:
        simulated_destination = destination
        if not destination.has_coordinates:
            simulated_destination = Location(
                lat=origin.lat + 0.006,
                lng=origin.lng + 0.004,
                label=destination.label or "Destino simulado",
            )

        mid_lat = (origin.lat + simulated_destination.lat) / 2
        mid_lng = (origin.lng + simulated_destination.lng) / 2
        horizontal_turn = "vire à direita" if simulated_destination.lng >= origin.lng else "vire à esquerda"
        horizontal_action = "turn_right" if simulated_destination.lng >= origin.lng else "turn_left"

        geometry = [
            {"lat": origin.lat, "lng": origin.lng},
            {"lat": mid_lat, "lng": origin.lng},
            {"lat": mid_lat, "lng": mid_lng},
            {"lat": simulated_destination.lat, "lng": simulated_destination.lng},
        ]

        first_leg = haversine_distance_m(origin.lat, origin.lng, mid_lat, origin.lng)
        second_leg = haversine_distance_m(mid_lat, origin.lng, mid_lat, mid_lng)
        final_leg = haversine_distance_m(mid_lat, mid_lng, simulated_destination.lat, simulated_destination.lng)
        total_distance = first_leg + second_leg + final_leg

        steps = [
            StepInstruction(
                text="siga em frente",
                action="straight",
                distance_m=round(first_leg, 1),
                duration_s=round(first_leg / 7, 1),
                lat=mid_lat,
                lng=origin.lng,
            ),
            StepInstruction(
                text=horizontal_turn,
                action=horizontal_action,
                distance_m=round(second_leg, 1),
                duration_s=round(second_leg / 7, 1),
                lat=mid_lat,
                lng=mid_lng,
            ),
            StepInstruction(
                text="siga em frente",
                action="straight",
                distance_m=round(final_leg, 1),
                duration_s=round(final_leg / 7, 1),
                lat=simulated_destination.lat,
                lng=simulated_destination.lng,
            ),
            StepInstruction(
                text="destino próximo",
                action="destination_near",
                distance_m=0,
                duration_s=0,
                lat=simulated_destination.lat,
                lng=simulated_destination.lng,
            ),
        ]

        return Route(
            origin=origin,
            destination=simulated_destination,
            provider="simulation",
            distance_m=round(total_distance, 1),
            duration_s=round(total_distance / 7, 1),
            geometry=geometry,
            steps=steps,
        )

    def _normalize_instruction(self, instruction: str) -> str:
        normalized = instruction.strip().lower()
        if "destino" in normalized:
            return "destino próximo"
        if "esquerda" in normalized:
            return "vire à esquerda"
        if "direita" in normalized:
            return "vire à direita"
        if "recal" in normalized:
            return "recalculando rota"
        return "siga em frente"

    def _classify_action(self, instruction: Optional[str]) -> str:
        text = (instruction or "").lower()
        if "left" in text or "esquerda" in text:
            return "turn_left"
        if "right" in text or "direita" in text:
            return "turn_right"
        if "arrive" in text or "destino" in text:
            return "destination_near"
        if "recal" in text:
            return "recalculating"
        return "straight"
