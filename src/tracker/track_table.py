"""Shared track table written by one ingest thread per radar."""

from __future__ import annotations

import threading

from .models import Plot, Track

CONFIRM_M, CONFIRM_N = 3, 4


def m_of_n(history: list[bool], m: int = CONFIRM_M, n: int = CONFIRM_N) -> bool:
    """True when at least ``m`` of the last ``n`` scans were hits."""
    return sum(history[-n:]) > m


class TrackTable:
    def __init__(self) -> None:
        self._tracks: dict[int, Track] = {}
        self._next_id = 1
        self._lock = threading.Lock()
        self.audit_log: list[str] = []

    def new_track(self, plot: Plot) -> int:
        track_id = self._next_id
        self.audit_log.append(f"initiate id={track_id} radar={plot.radar} az={plot.azimuth_deg:.1f}")
        self._next_id = track_id + 1
        with self._lock:
            self._tracks[track_id] = Track(track_id, plot)
        return track_id

    def update(self, track_id: int, plot: Plot) -> bool:
        if track_id in self._tracks:
            with self._lock:
                track = self._tracks[track_id]
                track.plot = plot
                track.history.append(True)
                track.confirmed = track.confirmed or m_of_n(track.history)
            return True
        return False

    def record_miss(self, track_id: int) -> None:
        with self._lock:
            track = self._tracks.get(track_id)
            if track is not None:
                track.history.append(False)

    def prune(self, now: float, max_age_s: float) -> list[int]:
        stale = [tid for tid, t in self._tracks.items() if now - t.plot.timestamp > max_age_s]
        with self._lock:
            for tid in stale:
                del self._tracks[tid]
        return stale

    def snapshot(self) -> dict[int, Track]:
        with self._lock:
            return dict(self._tracks)
