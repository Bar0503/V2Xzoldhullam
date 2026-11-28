from pathlib import Path

import pytest

from v2x_glosa.metrics import Passage, PassageTracker, green_arrival_rate, summarize_tripinfo

TLS = {"A", "B"}


def test_passage_without_stop_counts_as_green_arrival() -> None:
    tracker = PassageTracker(TLS, approach_m=150.0, stop_speed=0.1)
    assert tracker.update("v", "A", 300.0, 13.0) is None
    assert tracker.update("v", "A", 100.0, 8.0) is None  # GLOSA-lassítás, de nem áll meg
    assert tracker.update("v", "B", 400.0, 10.0) == Passage("v", "A", stopped=False)


def test_stop_in_approach_is_recorded_and_resets_for_next_tls() -> None:
    tracker = PassageTracker(TLS, approach_m=150.0, stop_speed=0.1)
    tracker.update("v", "A", 20.0, 0.0)  # áll a pirosnál
    assert tracker.update("v", "B", 300.0, 5.0) == Passage("v", "A", stopped=True)
    assert tracker.update("v", None, 0.0, 13.0) == Passage("v", "B", stopped=False)


def test_stop_far_from_light_is_ignored_and_foreign_tls_not_counted() -> None:
    tracker = PassageTracker(TLS, approach_m=150.0, stop_speed=0.1)
    tracker.update("v", "A", 400.0, 0.0)  # a közelítő szakaszon kívül állt (pl. sor vége)
    assert tracker.update("v", "X", 100.0, 10.0) == Passage("v", "A", stopped=False)
    assert tracker.update("v", None, 0.0, 10.0) is None  # X nem folyosói lámpa


def test_forget_drops_unfinished_approach() -> None:
    tracker = PassageTracker(TLS, approach_m=150.0, stop_speed=0.1)
    tracker.update("v", "A", 50.0, 0.0)
    tracker.forget("v")
    assert tracker.update("v", "B", 100.0, 10.0) is None


def test_green_arrival_rate() -> None:
    assert green_arrival_rate([]) == 0.0
    passages = [Passage("a", "A", False), Passage("b", "A", True), Passage("c", "B", False), Passage("d", "B", False)]
    assert green_arrival_rate(passages) == pytest.approx(0.75)


def test_summarize_tripinfo_units(tmp_path: Path) -> None:
    xml = """<tripinfos>
      <tripinfo id="corridor_EB.0" duration="200" routeLength="2000" waitingTime="40" waitingCount="2" timeLoss="60">
        <emissions CO2_abs="400000" fuel_abs="148400"/>
      </tripinfo>
      <tripinfo id="bg1" duration="50" routeLength="500" waitingTime="0" waitingCount="0" timeLoss="1">
        <emissions CO2_abs="1" fuel_abs="1"/>
      </tripinfo>
    </tripinfos>"""
    path = tmp_path / "tripinfo.xml"
    path.write_text(xml, encoding="utf-8")
    s = summarize_tripinfo(path, "corridor_", fuel_density_g_per_l=742.0)
    assert s["vehicles"] == 1
    assert s["co2_g_per_km"] == pytest.approx(200.0)  # 400 g / 2 km
    assert s["fuel_l_per_100km"] == pytest.approx(10.0)  # 148,4 g / 742 g/l = 0,2 l / 2 km
