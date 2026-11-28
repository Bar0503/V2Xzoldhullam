import dataclasses
from pathlib import Path

import pytest

from v2x_glosa.config import load_config, validate_config

REPO = Path(__file__).resolve().parents[1]


def test_default_config_loads_and_is_valid() -> None:
    cfg = load_config(REPO / "config" / "default.yaml")
    assert validate_config(cfg) is cfg
    assert cfg.v2x.range_m == 200.0 and cfg.glosa.min_speed == 5.0 and not cfg.glosa.use_queue


@pytest.mark.parametrize(
    ("section", "field", "value"),
    [
        ("v2x", "penetration", 1.5),
        ("v2x", "range_m", 0.0),
        ("v2x", "packet_loss", -0.1),
        ("v2x", "delay_steps", -1),
        ("glosa", "min_speed", 0.0),
        ("rsu", "scope", "valahol"),
    ],
)
def test_invalid_overrides_are_rejected(section: str, field: str, value: object) -> None:
    cfg = load_config(REPO / "config" / "default.yaml")
    bad = dataclasses.replace(cfg, **{section: dataclasses.replace(getattr(cfg, section), **{field: value})})
    with pytest.raises(ValueError):
        validate_config(bad)
