"""Cell-averaging CFAR detection over one range profile."""

from __future__ import annotations

from .models import Plot


def ca_cfar(power: list[float], guard: int = 2, train: int = 8, scale: float = 4.0) -> list[int]:
    """Return the indices of range cells that exceed the CFAR threshold.

    For each cell under test, the noise level is the mean of up to ``train`` training cells on
    each side. The ``guard`` cells next to the cell under test are skipped so that energy from
    the target itself does not raise its own threshold.
    """
    hits = []
    n = len(power)
    for i in range(n):
        lo = max(0, i - guard - train)
        hi = min(n, i + guard + train + 1)
        window = power[lo:i] + power[i + 1:hi]
        noise = sum(window) / len(window)
        if power[i] > scale * noise:
            hits.append(i)
    return hits


def plots_from_profile(radar: str, power: list[float], bin_size_m: float, azimuth_deg: float,
                       elevation_deg: float, timestamp: float) -> list[Plot]:
    """Turn one range profile into plots, one per CFAR hit, at the centre of each range cell."""
    return [Plot(radar, (i + 0.5) * bin_size_m, azimuth_deg, elevation_deg, timestamp)
            for i in ca_cfar(power)]
