import math
from pathlib import Path

import pytest

from v2x_glosa.config import load_config
from v2x_glosa.rsu import centroid, is_selected, place_rsus
from v2x_glosa.viz import circle_shape

REPO = Path(__file__).resolve().parents[1]


def test_centroid() -> None:
    assert centroid([(0.0, 0.0), (2.0, 0.0), (2.0, 2.0), (0.0, 2.0)]) == (1.0, 1.0)
    with pytest.raises(ValueError):
        centroid([])


def test_is_selected() -> None:
    assert is_selected({"Füredi út", "Mester utca"}, "corridor", "Füredi út")
    assert not is_selected({"Mester utca"}, "corridor", "Füredi út")
    assert is_selected({"Mester utca"}, "all", "Füredi út")


def test_circle_shape_points_on_radius() -> None:
    shape = circle_shape((10.0, -5.0), 200.0, 48)
    assert len(shape) == 48
    assert all(math.isclose(math.dist((10.0, -5.0), p), 200.0) for p in shape)


def test_place_rsus_on_real_network() -> None:
    cfg = load_config(REPO / "config" / "default.yaml")
    net = REPO / cfg.scenario.net_file
    corridor = place_rsus(net, "corridor", cfg.scenario.corridor_street)
    everything = place_rsus(net, "all", cfg.scenario.corridor_street)
    assert len(corridor) == 6  # a Füredi út 6 lámpája (M1)
    assert len(everything) == 27
    assert len({r.rsu_id for r in everything}) == 27
