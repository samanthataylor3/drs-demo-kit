"""Track report message layout shared with the display subsystem.

CHANGE-CONTROLLED: this file mirrors the interface control document (ICD).
Edits need an approved change request. Agents must not edit it without one.
"""

from dataclasses import dataclass

ICD_VERSION = "3.2"


@dataclass(frozen=True)
class TrackReport:
    track_id: int
    bearing_deg: float
    range_m: float
    timestamp: float
    sensor: str
