"""Location resolution: name -> lat/lon/timezone/elevation.

Wraps geocoder's geonames backend (same as the original notebook) but adds:
- API key from env var instead of hardcoded
- basic error handling instead of silent None fields
"""
import os
import geocoder


class LocationError(RuntimeError):
    pass


def resolve_location(place_name: str) -> dict:
    """Resolve a 'City, State' style string to lat/lon/timezone/elevation."""
    key = os.environ.get("GEONAMES_USERNAME")
    if not key:
        raise LocationError(
            "Set the GEONAMES_USERNAME environment variable "
            "(free account at https://www.geonames.org/login)"
        )

    loc = geocoder.geonames(place_name, key=key)
    if not loc.ok or not getattr(loc, "geonames_id", None):
        raise LocationError(f"Could not resolve location: {place_name!r}")

    loc_data = geocoder.geonames(loc.geonames_id, key=key, method="details", maxrows=1)
    raw = loc_data.raw

    lat = raw.get("lat")
    lng = raw.get("lng")
    tz_block = raw.get("timezone") or {}
    tz = tz_block.get("timeZoneId")
    elevation = raw.get("elevation")

    if lat is None or lng is None or tz is None:
        raise LocationError(f"Incomplete location data for {place_name!r}: {raw}")

    return {
        "name": place_name,
        "latitude": float(lat),
        "longitude": float(lng),
        "timezone": tz,
        "elevation_m": float(elevation) if elevation is not None else 0.0,
    }
