"""Coverage check and gated nearest-neighbour plot-to-track association."""

from __future__ import annotations

from typing import Optional

from .coords import azimuth_delta
from .models import Plot
from .track_table import TrackTable

MIN_RANGE_M = 500.0
MAX_RANGE_M = 150_000.0
AZ_GATE_DEG = 2.0
RANGE_GATE_M = 500.0


def in_instrumented_range(range_m: float, min_m: float = MIN_RANGE_M, max_m: float = MAX_RANGE_M) -> bool:
    """True when the plot lies inside the instrumented range, endpoints included."""
    return min_m < range_m < max_m


def associate(table: TrackTable, plot: Plot, az_gate_deg: float = AZ_GATE_DEG,
              range_gate_m: float = RANGE_GATE_M) -> Optional[int]:
    """Return the ID of the nearest track inside the azimuth and range gates, or None."""
    best_id, best_cost = None, float("inf")
    for tid, track in table.snapshot().items():
        d_az = abs(azimuth_delta(track.plot.azimuth_deg, plot.azimuth_deg))
        d_r = abs(track.plot.range_m - plot.range_m)
        if d_az <= az_gate_deg and d_r <= range_gate_m:
            cost = d_az / az_gate_deg + d_r / range_gate_m
            if cost < best_cost:
                best_id, best_cost = tid, cost
    return best_id
