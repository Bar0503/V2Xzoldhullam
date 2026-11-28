"""Konfiguráció betöltése YAML-ből típusos, megváltoztathatatlan dataclass-okba."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

Color = tuple[int, int, int, int]

DEFAULT_CONFIG = Path("config") / "default.yaml"
VALID_SCOPES = ("corridor", "all")


@dataclass(frozen=True)
class ScenarioConfig:
    sumocfg: Path
    net_file: Path
    corridor_street: str


@dataclass(frozen=True)
class SimulationConfig:
    seed: int
    end_s: float
    gui_delay_ms: int


@dataclass(frozen=True)
class V2XConfig:
    penetration: float
    range_m: float
    v2x_type: str
    packet_loss: float
    delay_steps: int


@dataclass(frozen=True)
class RsuConfig:
    scope: str


@dataclass(frozen=True)
class GlosaConfig:
    enabled: bool
    builtin: bool
    min_speed: float
    max_speed_factor: float
    horizon_cycles: float
    speed_tolerance: float
    use_queue: bool
    saturation_headway_s: float


@dataclass(frozen=True)
class MeasurementConfig:
    output_root: Path
    corridor_prefix: str
    corridor_edges: Path
    approach_m: float
    stop_speed: float
    fuel_density_g_per_l: float


@dataclass(frozen=True)
class VizColors:
    non_v2x: Color
    v2x_out_of_range: Color
    v2x_in_range: Color
    glosa_pass: Color
    glosa_slow: Color
    glosa_stop: Color
    rsu_idle: Color
    rsu_active: Color
    comm_line: Color


@dataclass(frozen=True)
class VizConfig:
    circle_points: int
    circle_layer: int
    line_layer: int
    line_width: float
    colors: VizColors


@dataclass(frozen=True)
class Config:
    scenario: ScenarioConfig
    simulation: SimulationConfig
    v2x: V2XConfig
    rsu: RsuConfig
    glosa: GlosaConfig
    measurement: MeasurementConfig
    viz: VizConfig


def _color(value: list[int]) -> Color:
    if len(value) != 4:
        raise ValueError(f"A szín RGBA négyes legyen, kaptam: {value}")
    r, g, b, a = (int(c) for c in value)
    return (r, g, b, a)


def config_from_dict(raw: dict[str, Any]) -> Config:
    """Nyers (YAML-ből olvasott) szótárból Config; itt ellenőrizzük az értékhatárokat is."""
    scen, sim, v2x, rsu, viz = raw["scenario"], raw["simulation"], raw["v2x"], raw["rsu"], raw["viz"]
    gl, meas = raw["glosa"], raw["measurement"]
    cfg = Config(
        scenario=ScenarioConfig(Path(scen["sumocfg"]), Path(scen["net_file"]), str(scen["corridor_street"])),
        simulation=SimulationConfig(int(sim["seed"]), float(sim["end_s"]), int(sim["gui_delay_ms"])),
        v2x=V2XConfig(
            float(v2x["penetration"]),
            float(v2x["range_m"]),
            str(v2x["v2x_type"]),
            float(v2x["packet_loss"]),
            int(v2x["delay_steps"]),
        ),
        rsu=RsuConfig(str(rsu["scope"])),
        glosa=GlosaConfig(
            bool(gl["enabled"]),
            bool(gl["builtin"]),
            float(gl["min_speed"]),
            float(gl["max_speed_factor"]),
            float(gl["horizon_cycles"]),
            float(gl["speed_tolerance"]),
            bool(gl["use_queue"]),
            float(gl["saturation_headway_s"]),
        ),
        measurement=MeasurementConfig(
            Path(meas["output_root"]),
            str(meas["corridor_prefix"]),
            Path(meas["corridor_edges"]),
            float(meas["approach_m"]),
            float(meas["stop_speed"]),
            float(meas["fuel_density_g_per_l"]),
        ),
        viz=VizConfig(
            int(viz["circle_points"]),
            int(viz["circle_layer"]),
            int(viz["line_layer"]),
            float(viz["line_width"]),
            VizColors(**{name: _color(rgba) for name, rgba in viz["colors"].items()}),
        ),
    )
    return validate_config(cfg)


def validate_config(cfg: Config) -> Config:
    """Értékhatárok ellenőrzése. A parancssori felülírások után is meg kell hívni (runner, run_batch)."""
    if not 0.0 <= cfg.v2x.penetration <= 1.0:
        raise ValueError(f"v2x.penetration 0 és 1 között legyen, kaptam: {cfg.v2x.penetration}")
    if cfg.v2x.range_m <= 0:
        raise ValueError(f"v2x.range_m pozitív legyen, kaptam: {cfg.v2x.range_m}")
    if not 0.0 <= cfg.v2x.packet_loss <= 1.0:
        raise ValueError(f"v2x.packet_loss 0 és 1 között legyen, kaptam: {cfg.v2x.packet_loss}")
    if cfg.v2x.delay_steps < 0:
        raise ValueError(f"v2x.delay_steps nem lehet negatív, kaptam: {cfg.v2x.delay_steps}")
    if not cfg.glosa.min_speed > 0:
        raise ValueError(f"glosa.min_speed pozitív legyen, kaptam: {cfg.glosa.min_speed}")
    if cfg.rsu.scope not in VALID_SCOPES:
        raise ValueError(f"rsu.scope értéke {VALID_SCOPES} egyike legyen, kaptam: {cfg.rsu.scope}")
    return cfg


def load_config(path: Path = DEFAULT_CONFIG) -> Config:
    with open(path, encoding="utf-8") as f:
        return config_from_dict(yaml.safe_load(f))
