from dataclasses import dataclass
from typing import Dict, Optional


@dataclass
class Location:
    lat: Optional[float]
    lng: Optional[float]
    label: Optional[str] = None

    @property
    def has_coordinates(self) -> bool:
        return self.lat is not None and self.lng is not None

    def to_dict(self) -> Dict:
        data = {
            "lat": self.lat,
            "lng": self.lng,
        }
        if self.label:
            data["label"] = self.label
        return data
