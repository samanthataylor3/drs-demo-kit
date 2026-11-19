"""Fan plots from several radars into the shared table, one thread per radar."""

from __future__ import annotations

import threading
from collections.abc import Iterable

from .association import associate, in_instrumented_range
from .models import Plot
from .track_table import TrackTable


def _feed(table: TrackTable, plots: Iterable[Plot]) -> None:
    for plot in plots:
        if not in_instrumented_range(plot.range_m):
            continue
        track_id = associate(table, plot)
        if track_id is None:
            table.new_track(plot)
        else:
            table.update(track_id, plot)


def ingest(table: TrackTable, feeds: dict[str, list[Plot]]) -> None:
    threads = [threading.Thread(target=_feed, args=(table, plots)) for plots in feeds.values()]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
