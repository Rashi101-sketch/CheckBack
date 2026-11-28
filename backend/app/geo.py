"""Small geometry helpers: WKT outage polygons, point-in-polygon, distances.

Kept dependency-free on purpose. Outage areas from Network Availability arrive as
WKT MULTIPOLYGON strings, e.g. "MULTIPOLYGON(((144.96 -37.82,144.97 -37.82,...)))".
"""
from __future__ import annotations

import math
import re

Ring = list[tuple[float, float]]  # (lon, lat)

# Offline lookup used to turn a retrieved location area into a suburb/postcode,
# so Network Availability can be asked about the place the device actually is.
SUBURBS = [
    {"suburb": "MELBOURNE", "state": "VIC", "postcode": "3000", "lat": -37.8136, "lon": 144.9631},
    {"suburb": "CARLTON", "state": "VIC", "postcode": "3053", "lat": -37.8001, "lon": 144.9671},
    {"suburb": "SOUTHBANK", "state": "VIC", "postcode": "3006", "lat": -37.8226, "lon": 144.9580},
    {"suburb": "DOCKLANDS", "state": "VIC", "postcode": "3008", "lat": -37.8160, "lon": 144.9460},
    {"suburb": "EAST MELBOURNE", "state": "VIC", "postcode": "3002", "lat": -37.8156, "lon": 144.9850},
]


def parse_wkt(wkt: str | None) -> list[Ring]:
    """Return the outer ring of each polygon in a WKT POLYGON or MULTIPOLYGON."""
    if not wkt:
        return []
    text = wkt.strip().upper()
    if not (text.startswith("MULTIPOLYGON") or text.startswith("POLYGON")):
        return []
    rings: list[Ring] = []
    # An outer ring is the coordinate list that directly follows "((".
    # Holes follow "),(" so they are skipped, which is fine for outage areas.
    for outer in re.findall(r"\(\(([^()]*)\)", text):
        pts: Ring = []
        for pair in outer.split(","):
            parts = pair.strip().split()
            if len(parts) >= 2:
                pts.append((float(parts[0]), float(parts[1])))
        if len(pts) >= 3:
            rings.append(pts)
    return rings


def point_in_ring(lon: float, lat: float, ring: Ring) -> bool:
    inside = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i]
        xj, yj = ring[j]
        if (yi > lat) != (yj > lat):
            x_cross = (xj - xi) * (lat - yi) / (yj - yi) + xi
            if lon < x_cross:
                inside = not inside
        j = i
    return inside


def point_in_area(lat: float, lon: float, rings: list[Ring]) -> bool:
    return any(point_in_ring(lon, lat, ring) for ring in rings)


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6_371_000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def centroid(rings: list[Ring]) -> tuple[float, float]:
    """Return (lat, lon): the mean of all vertices. Good enough for small areas."""
    pts = [p for ring in rings for p in ring]
    lon = sum(p[0] for p in pts) / len(pts)
    lat = sum(p[1] for p in pts) / len(pts)
    return lat, lon


def covering_circle(rings: list[Ring], min_radius_m: float = 1000.0) -> tuple[float, float, float]:
    """A circle (lat, lon, radius) that covers the outage area.

    Location Verification only accepts circles, and the sandbox rejects radii under 1 km.
    """
    lat, lon = centroid(rings)
    radius = max(haversine_m(lat, lon, p[1], p[0]) for ring in rings for p in ring)
    return lat, lon, max(min_radius_m, math.ceil(radius / 50) * 50)


def nearest_suburb(lat: float, lon: float) -> dict:
    return min(SUBURBS, key=lambda s: haversine_m(lat, lon, s["lat"], s["lon"]))
