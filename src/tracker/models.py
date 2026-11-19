"""Plot and track records shared by the processing chain."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Plot:
    """One detection from one radar scan. Range in metres, angles in degrees, time in seconds."""

    radar: str
    range_m: float
    azimuth_deg: float
    elevation_deg: float
    timestamp: float


@dataclass
class Track:
    track_id: int
    plot: Plot
    history: list[bool] = field(default_factory=lambda: [True])
    confirmed: bool = False
