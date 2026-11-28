"""Fő ciklus: a SUMO léptetése TraCI-n keresztül, és lépésenként a modulok meghívása.

Futtatás (WSL terminál, aktivált venv, a repó gyökeréből):
    python -m v2x_glosa.runner --gui                         # GUI-demó
    python -m v2x_glosa.runner                               # fej nélküli futás, ugyanazzal a logikával
    python -m v2x_glosa.runner --gui --penetration 1.0 --track corridor_EB.20
    python -m v2x_glosa.runner --no-glosa                    # csak V2X-lefedettség, sebességajánlás nélkül
    python -m v2x_glosa.runner --record S1 --penetration 1.0 --seed 1   # mérés: output/S1/p1.00/s1/
"""

from __future__ import annotations

import argparse
import dataclasses
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import traci
import yaml

from v2x_glosa.advisor import GlosaAdvisor
from v2x_glosa.config import DEFAULT_CONFIG, Config, load_config
from v2x_glosa.glosa import GlosaState
from v2x_glosa.metrics import (
    GreenArrivalCollector,
    RunMetrics,
    green_arrival_rate,
    mean_accel_std,
    summarize_tripinfo,
)
from v2x_glosa.rsu import place_rsus
from v2x_glosa.v2x import EquipmentAssigner, V2XNetwork, V2XState, assign_to_nearest
from v2x_glosa.viz import DisplayState, V2XViz

TRACK_ZOOM = 800.0  # a követett jármű nagyítása a GUI-ban


@dataclass
class RunSummary:
    steps: int = 0
    equipped_total: int = 0
    served_vehicle_steps: int = 0  # összesen hány (jármű, lépés) párt szolgált ki RSU
    max_served: int = 0  # egy lépésben egyszerre kiszolgált járművek maximuma
    advice_steps: Counter[GlosaState] = field(default_factory=Counter)  # (jármű, lépés) párok állapotonként
    metrics: RunMetrics | None = None  # csak --record esetén


def build_command(cfg: Config, gui: bool, extra_args: list[str] | None = None) -> list[str]:
    binary = "sumo-gui" if gui else "sumo"
    cmd = [binary, "-c", str(cfg.scenario.sumocfg), "--seed", str(cfg.simulation.seed)]
    if gui:
        cmd += ["--start", "--quit-on-end", "--delay", str(cfg.simulation.gui_delay_ms)]
    return cmd + (extra_args or [])


def run_dir(cfg: Config, scenario: str) -> Path:
    """Kimeneti mappa egy futáshoz: output/<forgatókönyv>/p<penetráció>/s<seed>/."""
    return cfg.measurement.output_root / scenario / f"p{cfg.v2x.penetration:.2f}" / f"s{cfg.simulation.seed}"


def recording_args(cfg: Config, out: Path) -> list[str]:
    """SUMO-kimenetek a méréshez: tripinfo emissziókkal, és a folyosóra szűrt FCD gyorsulással."""
    return [
        "--tripinfo-output", str(out / "tripinfo.xml"),
        "--device.emissions.probability", "1",
        "--fcd-output", str(out / "fcd.xml"),
        "--fcd-output.acceleration",
        "--fcd-output.filter-edges.input-file", str(cfg.measurement.corridor_edges),
    ]  # fmt: skip


def config_to_dict(cfg: Config) -> dict[str, Any]:
    """A ténylegesen használt paraméterek YAML-barát formában (Path → str, tuple → list)."""

    def plain(value: Any) -> Any:
        if isinstance(value, dict):
            return {k: plain(v) for k, v in value.items()}
        if isinstance(value, (list, tuple)):
            return [plain(v) for v in value]
        if isinstance(value, Path):
            return str(value)
        return value

    return plain(dataclasses.asdict(cfg))


def run(
    cfg: Config,
    gui: bool,
    track: str | None = None,
    extra_args: list[str] | None = None,
    record: str | None = None,
) -> RunSummary:
    rsus = place_rsus(cfg.scenario.net_file, cfg.rsu.scope, cfg.scenario.corridor_street)
    print(f"{len(rsus)} RSU ({cfg.rsu.scope}): " + ", ".join(f"{r.rsu_id}={r.tls_id}" for r in rsus))

    out = run_dir(cfg, record) if record else None
    if out:
        out.mkdir(parents=True, exist_ok=True)
        (out / "params.yaml").write_text(yaml.safe_dump(config_to_dict(cfg), allow_unicode=True), encoding="utf-8")
        extra_args = (extra_args or []) + recording_args(cfg, out)
    m = cfg.measurement
    collector = (
        GreenArrivalCollector({r.tls_id for r in rsus}, m.corridor_prefix, m.approach_m, m.stop_speed) if out else None
    )

    traci.start(build_command(cfg, gui, extra_args))
    summary = RunSummary()
    try:
        network = V2XNetwork(rsus, cfg.v2x.range_m)
        network.setup()
        assigner = EquipmentAssigner(cfg.v2x.penetration, cfg.simulation.seed, cfg.v2x.v2x_type)
        advisor = GlosaAdvisor(rsus, cfg.glosa) if cfg.glosa.enabled else None
        if advisor:
            advisor.setup()
        viz = V2XViz(rsus, cfg.v2x.range_m, cfg.viz) if gui else None
        if viz:
            viz.setup()

        while traci.simulation.getTime() < cfg.simulation.end_s and traci.simulation.getMinExpectedNumber() > 0:
            traci.simulationStep()
            departed = traci.simulation.getDepartedIDList()
            arrived = list(traci.simulation.getArrivedIDList())
            assigner.on_departed(departed)
            assigner.on_arrived(arrived)
            if advisor:
                advisor.forget(arrived)  # célba ért járműnek már nem küldünk parancsot

            coverage = network.coverage(assigner.equipped)
            serving = assign_to_nearest(coverage, network.rsu_positions)
            advices = advisor.step(serving) if advisor else {}

            if viz:
                states: dict[str, DisplayState] = {
                    veh_id: advices[veh_id].state if veh_id in advices else V2XState.OUT_OF_RANGE
                    for veh_id in assigner.equipped
                }
                viz.update(coverage, serving, states, advices)
                viz.forget(arrived)
                if track and track in departed:
                    traci.gui.trackVehicle(traci.gui.DEFAULT_VIEW, track)
                    traci.gui.setZoom(traci.gui.DEFAULT_VIEW, TRACK_ZOOM)

            summary.steps += 1
            summary.equipped_total += sum(1 for v in departed if v in assigner.equipped)
            summary.served_vehicle_steps += len(serving)
            summary.max_served = max(summary.max_served, len(serving))
            summary.advice_steps.update(a.state for a in advices.values())
            if collector:
                collector.step(list(departed), arrived)
    finally:
        traci.close()

    if out and collector:
        trip = summarize_tripinfo(out / "tripinfo.xml", m.corridor_prefix, m.fuel_density_g_per_l)
        metrics = RunMetrics(
            **trip,
            accel_std_ms2=mean_accel_std(out / "fcd.xml", m.corridor_prefix),
            green_arrival_rate=green_arrival_rate(collector.passages),
            passages=len(collector.passages),
        )
        metrics.to_json(out / "metrics.json")
        summary.metrics = metrics
        print(f"Mérés mentve: {out}")
    return summary


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="V2X/GLOSA szimuláció futtatása")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--gui", action="store_true", help="sumo-gui a fej nélküli sumo helyett")
    parser.add_argument("--penetration", type=float, help="felülírja: v2x.penetration")
    parser.add_argument("--range", type=float, dest="range_m", help="felülírja: v2x.range_m")
    parser.add_argument("--no-glosa", action="store_true", help="sebességajánlás kikapcsolása")
    parser.add_argument("--track", help="GUI-ban ezt a járművet követi a kamera (pl. corridor_EB.20)")
    parser.add_argument("--seed", type=int, help="felülírja: simulation.seed")
    parser.add_argument("--v-min", type=float, dest="v_min", help="felülírja: glosa.min_speed (m/s)")
    parser.add_argument("--record", metavar="FORGATÓKÖNYV", help="mérés: kimenetek az output/<név>/... mappába")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    cfg = load_config(args.config)
    if args.seed is not None:
        cfg = dataclasses.replace(cfg, simulation=dataclasses.replace(cfg.simulation, seed=args.seed))
    if args.penetration is not None:
        cfg = dataclasses.replace(cfg, v2x=dataclasses.replace(cfg.v2x, penetration=args.penetration))
    if args.range_m is not None:
        cfg = dataclasses.replace(cfg, v2x=dataclasses.replace(cfg.v2x, range_m=args.range_m))
    if args.no_glosa:
        cfg = dataclasses.replace(cfg, glosa=dataclasses.replace(cfg.glosa, enabled=False))
    if args.v_min is not None:
        cfg = dataclasses.replace(cfg, glosa=dataclasses.replace(cfg.glosa, min_speed=args.v_min))
    summary = run(cfg, args.gui, track=args.track, record=args.record)
    print(
        f"Lépések: {summary.steps} | V2X-es jármű: {summary.equipped_total} | "
        f"egyszerre kiszolgált max.: {summary.max_served} | "
        f"átlagosan kiszolgált / lépés: {summary.served_vehicle_steps / max(summary.steps, 1):.1f}"
    )
    if summary.advice_steps:
        print("Ajánlások (jármű·lépés): " + ", ".join(f"{s.value}: {n}" for s, n in summary.advice_steps.items()))
    if summary.metrics:
        print("Folyosó: " + ", ".join(f"{k}={v:.3g}" for k, v in dataclasses.asdict(summary.metrics).items()))


if __name__ == "__main__":
    main()
