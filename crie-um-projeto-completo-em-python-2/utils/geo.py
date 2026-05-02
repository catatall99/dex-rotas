from math import asin, cos, radians, sin, sqrt
from typing import Dict, List


EARTH_RADIUS_M = 6_371_000


def haversine_distance_m(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Return the approximate distance between two coordinates in meters."""
    d_lat = radians(lat2 - lat1)
    d_lng = radians(lng2 - lng1)
    r_lat1 = radians(lat1)
    r_lat2 = radians(lat2)

    a = sin(d_lat / 2) ** 2 + cos(r_lat1) * cos(r_lat2) * sin(d_lng / 2) ** 2
    c = 2 * asin(sqrt(a))

    return EARTH_RADIUS_M * c


def distance_to_route_m(location: Dict[str, float], geometry: List[Dict[str, float]]) -> float:
    """Estimate distance to a route by comparing to each geometry point."""
    if not geometry:
        return 0

    return min(
        haversine_distance_m(
            location["lat"],
            location["lng"],
            point["lat"],
            point["lng"],
        )
        for point in geometry
    )
