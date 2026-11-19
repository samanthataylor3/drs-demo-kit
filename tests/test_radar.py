from tracker.association import associate, in_instrumented_range
from tracker.coords import azimuth_delta, to_enu, wrap_azimuth
from tracker.detection import ca_cfar
from tracker.models import Plot
from tracker.track_table import TrackTable, m_of_n


def test_wrap_azimuth():
    assert wrap_azimuth(370) == 10
    assert wrap_azimuth(-10) == 350


def test_azimuth_delta_simple():
    assert azimuth_delta(10, 30) == 20
    assert azimuth_delta(30, 10) == -20


def test_enu_boresight_north():
    east, north, up = to_enu(1000.0, 0.0, 0.0)
    assert abs(east) < 1e-9 and abs(north - 1000.0) < 1e-9 and abs(up) < 1e-9


def test_instrumented_range_inside():
    assert in_instrumented_range(10_000.0)


def test_cfar_isolated_target():
    power = [1.0] * 64
    power[30] = 40.0
    assert ca_cfar(power) == [30]


def test_confirm_all_hits():
    assert m_of_n([True, True, True, True])


def test_associate_close_plot():
    table = TrackTable()
    tid = table.new_track(Plot("radar_a", 10_000.0, 45.0, 1.0, 0.0))
    assert associate(table, Plot("radar_a", 10_050.0, 45.5, 1.0, 1.0)) == tid
