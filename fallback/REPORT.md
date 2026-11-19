# Code review report: src/

**Saved fallback copy for the demo.** A live run writes its own version to `review-out/REPORT.md`.

8 findings: 3 high, 4 medium, 1 low. Concurrency reviewer: 3 (1 high). Correctness reviewer: 5 (2 high).

| ID | Severity | Reviewer | Location | Title |
|---|---|---|---|---|
| CONC-1 | high | concurrency | src/tracker/track_table.py:25 | Track number allocated outside the lock |
| CORR-1 | high | correctness | src/tracker/coords.py:19 | azimuth_delta does not wrap across north |
| CORR-2 | high | correctness | src/tracker/coords.py:24 | to_enu passes degrees to math.sin and math.cos |
| CONC-2 | medium | concurrency | src/tracker/track_table.py:33 | Check-then-act in update |
| CONC-3 | medium | concurrency | src/tracker/track_table.py:49 | prune iterates the table without the lock |
| CORR-3 | medium | correctness | src/tracker/detection.py:20 | CA-CFAR noise estimate includes the guard cells |
| CORR-4 | medium | correctness | src/tracker/track_table.py:14 | M-of-N confirmation is off by one |
| CORR-5 | low | correctness | src/tracker/association.py:19 | in_instrumented_range excludes its endpoints |

## CONC-1: Track number allocated outside the lock
**Evidence:** new_track reads self._next_id on line 25 and writes it back on line 27 without holding self._lock. Two radar threads can read the same value and initiate two tracks with one number; scripts/prove_bugs.py shows duplicates. Breaks TRK-001.
**Fix:** Read, increment and insert under one `with self._lock:` block.

## CORR-1: azimuth_delta does not wrap across north
**Evidence:** azimuth_delta(359.5, 0.5) returns -359.0 instead of 1.0, so associate rejects a plot 1 degree from its track whenever the target crosses north and a duplicate track is initiated. Breaks CRD-001.
**Fix:** Return ((b - a + 180) % 360) - 180.

## CORR-2: to_enu passes degrees to math.sin and math.cos
**Evidence:** The docstring and module conventions say degrees, but math.cos/math.sin take radians. to_enu(10000, 90, 0) returns (8940, -4481, 0) instead of (10000, 0, 0). Breaks CRD-002.
**Fix:** Convert with math.radians before the trig calls.

## CONC-2: Check-then-act in update
**Evidence:** update checks `track_id in self._tracks` outside the lock, then indexes the dict inside it. If prune deletes the track in between, update raises KeyError. Breaks TRK-002.
**Fix:** Do the membership check inside the lock.

## CONC-3: prune iterates the table without the lock
**Evidence:** The comprehension on line 49 iterates self._tracks while other radar threads insert, which can raise `RuntimeError: dictionary changed size during iteration`. Breaks TRK-002.
**Fix:** Build the stale list inside the lock.

## CORR-3: CA-CFAR noise estimate includes the guard cells
**Evidence:** The window skips only the cell under test, so guard cells are averaged into the noise. With targets in cells 50 (40.0) and 52 (10.0) on a 1.0 floor, ca_cfar returns [50] instead of [50, 52]: the strong target masks its neighbour. Breaks DET-001.
**Fix:** Take training cells from [i-guard-train, i-guard) and (i+guard, i+guard+train].

## CORR-4: M-of-N confirmation is off by one
**Evidence:** m_of_n uses `> m`, so a track needs 4 of 4 hits. m_of_n([hit, miss, hit, hit]) returns False although 3 of the last 4 scans were hits. Breaks TRK-003.
**Fix:** Use `>= m`.

## CORR-5: in_instrumented_range excludes its endpoints
**Evidence:** The docstring says endpoints are included, but `min_m < range_m < max_m` drops a plot at exactly 500 m. Breaks ASC-001.
**Fix:** Use `min_m <= range_m <= max_m`.
