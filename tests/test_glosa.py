import math

import pytest

from v2x_glosa.glosa import GlosaState, GreenWindow, apply_queue, decide, speed_band
from v2x_glosa.signal_timing import green_windows

V_MIN, V_MAX = 5.0, 15.0


def test_pass_when_green_reached_at_own_speed() -> None:
    # 100 m, 13 m/s -> 7,7 s alatt odaér, a zöld még 20 s-ig tart
    advice = decide(100.0, 13.0, V_MIN, V_MAX, [GreenWindow(0.0, 20.0)])
    assert advice.state is GlosaState.PASS and advice.target_speed is None


def test_accelerate_to_catch_end_of_green() -> None:
    # 150 m, 10 m/s -> 15 s kellene, de a zöld 11 s múlva véget ér; 15 m/s-mal 10 s
    advice = decide(150.0, 10.0, V_MIN, V_MAX, [GreenWindow(0.0, 11.0), GreenWindow(60.0, 90.0)])
    assert advice.state is GlosaState.ACCELERATE
    assert advice.target_speed == pytest.approx(V_MAX)


def test_slow_down_to_arrive_at_start_of_next_green() -> None:
    # piros, a zöld 20 s múlva jön: 160 m / 20 s = 8 m/s
    advice = decide(160.0, 13.9, V_MIN, V_MAX, [GreenWindow(20.0, 50.0)])
    assert advice.state is GlosaState.SLOW_DOWN
    assert advice.target_speed == pytest.approx(8.0)
    assert advice.window == GreenWindow(20.0, 50.0)


def test_skip_unreachable_green_and_target_next() -> None:
    # a mostani zöld 3 s múlva véget ér, 200 m-ről v_max-szal sem érhető el -> a következőre céloz
    advice = decide(200.0, 13.9, V_MIN, V_MAX, [GreenWindow(0.0, 3.0), GreenWindow(25.0, 55.0)])
    assert advice.state is GlosaState.SLOW_DOWN
    assert advice.target_speed == pytest.approx(8.0)


def test_stop_when_required_speed_below_v_min() -> None:
    # 40 m, a zöld 30 s múlva: 1,3 m/s kellene < v_min
    advice = decide(40.0, 13.9, V_MIN, V_MAX, [GreenWindow(30.0, 60.0)])
    assert advice.state is GlosaState.STOP and advice.target_speed is None


def test_stopped_vehicle_at_green_passes() -> None:
    # álló jármű (saját tempója 13,9 m/s) zöldben: nem kell parancs, a SUMO elindítja
    assert decide(5.0, 13.9, V_MIN, V_MAX, [GreenWindow(0.0, 30.0)]).state is GlosaState.PASS


def test_fast_driver_is_not_told_to_slow_down_to_v_max() -> None:
    # saját tempója 16 m/s > v_max, de v_max-szal is zöldben ér oda -> nincs teendő
    assert decide(100.0, 16.0, V_MIN, V_MAX, [GreenWindow(0.0, 20.0)]).state is GlosaState.PASS


def test_apply_queue_delays_green_start_and_drops_full_windows() -> None:
    windows = [GreenWindow(0.0, 10.0), GreenWindow(20.0, 50.0)]
    assert apply_queue(windows, 0, 2.0) == windows
    # 3 álló jármű × 2 s: a mostani zöldből 6 s „elfogy”, a következő 26 s-kor kezdődik
    assert apply_queue(windows, 3, 2.0) == [GreenWindow(6.0, 10.0), GreenWindow(26.0, 50.0)]
    # 6 jármű × 2 s = 12 s: a mostani 10 s-os zöldet teljesen kitölti a sor
    assert apply_queue(windows, 6, 2.0) == [GreenWindow(32.0, 50.0)]


def test_queue_aware_decision_slows_more() -> None:
    # piros, a zöld 20 s múlva; 160 m: sor nélkül 8 m/s, 5 álló járművel (10 s) 160/30 = 5,33 m/s
    windows = [GreenWindow(20.0, 50.0)]
    plain = decide(160.0, 13.9, V_MIN, V_MAX, windows)
    queued = decide(160.0, 13.9, V_MIN, V_MAX, apply_queue(windows, 5, 2.0))
    assert plain.target_speed == pytest.approx(8.0)
    assert queued.target_speed == pytest.approx(160.0 / 30.0)


def test_speed_band() -> None:
    lo, hi = speed_band(100.0, GreenWindow(10.0, 20.0), V_MIN, V_MAX)
    assert (lo, hi) == pytest.approx((5.0, 10.0))
    lo, hi = speed_band(100.0, GreenWindow(0.0, 0.0), V_MIN, V_MAX)
    assert math.isinf(lo)  # lezárult ablak: elérhetetlen


def test_green_windows_from_program() -> None:
    # link 0: fázisok G(30) y(3) r(30) r(3) -> ciklus 66 s
    states = ["Gr", "yr", "rG", "ry"]
    durations = [30.0, 3.0, 30.0, 3.0]
    # most a 0. fázis közepén vagyunk, 10 s van hátra
    windows = green_windows(states, durations, current_phase=0, remaining_s=10.0, link_index=0, horizon_s=132.0)
    # 0–10 zöld, 10–13 sárga, 13–43 piros, 43–46 piros, 46–76 újra zöld, ...
    assert windows[0] == GreenWindow(0.0, 10.0)
    assert windows[1] == GreenWindow(46.0, 76.0)
    # link 1 ugyanekkor piros: 13 s múlva vált zöldre, 30 s-ig
    assert green_windows(states, durations, 0, 10.0, 1, 132.0)[0] == GreenWindow(13.0, 43.0)


def test_green_windows_rejects_empty_program() -> None:
    with pytest.raises(ValueError):
        green_windows(["G"], [0.0], 0, 0.0, 0, 10.0)
