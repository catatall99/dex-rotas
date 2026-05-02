from dataclasses import dataclass, field
from typing import Dict, List, Optional
from uuid import uuid4

from models.location import Location


@dataclass
class StepInstruction:
    text: str
    action: str
    distance_m: float
    duration_s: float
    lat: Optional[float] = None
    lng: Optional[float] = None

    @property
    def has_coordinates(self) -> bool:
        return self.lat is not None and self.lng is not None

    def to_dict(self) -> Dict:
        data = {
            "instruction": self.text,
            "action": self.action,
            "distance_m": self.distance_m,
            "duration_s": self.duration_s,
        }

        if self.has_coordinates:
            data["location"] = {
                "lat": self.lat,
                "lng": self.lng,
            }

        return data


@dataclass
class Route:
    origin: Location
    destination: Location
    provider: str
    distance_m: float
    duration_s: float
    geometry: List[Dict[str, float]]
    steps: List[StepInstruction]
    route_id: str = field(default_factory=lambda: str(uuid4()))
    status: str = "active"
