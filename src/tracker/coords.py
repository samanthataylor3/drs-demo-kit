"""Angle helpers and polar-to-local conversion.

Conventions: azimuth is measured clockwise from true north, elevation up from the horizon,
both in degrees at every interface. Local frame is east-north-up (ENU), in metres.
"""

from __future__ import annotations

import math


def wrap_azimuth(deg: float) -> float:
    """Return the azimuth in [0, 360)."""
    return deg % 360.0


def azimuth_delta(a: float, b: float) -> float:
    """Smallest signed rotation from azimuth ``a`` to azimuth ``b``, in [-180, 180)."""
    return wrap_azimuth(b) - wrap_azimuth(a)


def to_enu(range_m: float, azimuth_deg: float, elevation_deg: float) -> tuple[float, float, float]:
    """Convert slant range, azimuth and elevation to east, north, up in metres."""
    ground = range_m * math.cos(elevation_deg)
    east = ground * math.sin(azimuth_deg)
    north = ground * math.cos(azimuth_deg)
    up = range_m * math.sin(elevation_deg)
    return east, north, up
