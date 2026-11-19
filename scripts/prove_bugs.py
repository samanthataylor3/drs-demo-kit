"""Presenter backup: shows the planted bugs without any agent. Run: python3 scripts/prove_bugs.py"""

from __future__ import annotations

import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from tracker.association import associate, in_instrumented_range  # noqa: E402
from tracker.coords import azimuth_delta, to_enu  # noqa: E402
from tracker.detection import ca_cfar  # noqa: E402
from tracker.models import Plot  # noqa: E402
from tracker.track_table import TrackTable, m_of_n  # noqa: E402

print("Correctness")
print(f"  azimuth_delta(350, 10) = {azimuth_delta(350, 10)}   expected 20")

table = TrackTable()
table.new_track(Plot("radar_a", 10_000.0, 359.5, 1.0, 0.0))
print(f"  associate plot at az 0.5 with track at az 359.5 = {associate(table, Plot('radar_a', 10_000.0, 0.5, 1.0, 1.0))}   expected 1")

e, n, u = to_enu(10_000.0, 90.0, 0.0)
print(f"  to_enu(10000 m, az 90, el 0) = ({e:.0f}, {n:.0f}, {u:.0f})   expected (10000, 0, 0)")

power = [1.0] * 100
power[50], power[52] = 40.0, 10.0
print(f"  ca_cfar with targets in cells 50 and 52 = {ca_cfar(power)}   expected [50, 52]")

print(f"  m_of_n(hit, miss, hit, hit) = {m_of_n([True, False, True, True])}   expected True (3 of 4)")
print(f"  in_instrumented_range(500 m) = {in_instrumented_range(500.0)}   expected True (endpoints included)")

print("Concurrency")
sys.setswitchinterval(1e-6)
dupes = 0
for _ in range(20):
    table = TrackTable()
    ids: list[int] = []
    plot = Plot("radar_a", 10_000.0, 0.0, 1.0, 0.0)

    def worker() -> None:
        for _ in range(2000):
            ids.append(table.new_track(plot))

    threads = [threading.Thread(target=worker) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    dupes += len(ids) - len(set(ids))
print(f"  duplicate track ids handed out across 20 runs: {dupes}   expected 0")
