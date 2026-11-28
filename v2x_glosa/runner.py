"""Fő ciklus: a SUMO léptetése TraCI-n keresztül, és lépésenként a modulok meghívása.

Futtatás (WSL terminál, aktivált venv, a repó gyökeréből):
    python -m v2x_glosa.runner --gui                 # GUI-demó
    python -m v2x_glosa.runner                       # fej nélküli futás, ugyanazzal a logikával
    python -m v2x_glosa.runner --gui --penetration 1.0 --range 300
"""

from __future__ import annotations

import argparse
import dataclasses
from dataclasses import dataclass
from pathlib import Path

import traci

from v2x_glosa.config import DEFAULT_CONFIG, Config, load_config
from v2x_glosa.rsu import place_rsus
from v2x_glosa.v2x import EquipmentAssigner, V2XNetwork, assign_to_nearest, classify
from v2x_glosa.viz import V2XViz


@dataclass
class RunSummary:
    steps: int = 0
    equipped_total: int = 0
    served_vehicle_steps: int = 0  # összesen hány (jármű, lépés) párt szolgált ki RSU
    max_served: int = 0  # egy lépésben egyszerre kiszolgált járművek maximuma


def build_command(cfg: Config, gui: bool) -> list[str]:
    binary = "sumo-gui" if gui else "sumo"
    cmd = [binary, "-c", str(cfg.scenario.sumocfg), "--seed", str(cfg.simulation.seed)]
    if gui:
        cmd += ["--start", "--quit-on-end", "--delay", str(cfg.simulation.gui_delay_ms)]
    return cmd


def run(cfg: Config, gui: bool) -> RunSummary:
    rsus = place_rsus(cfg.scenario.net_file, cfg.rsu.scope, cfg.scenario.corridor_street)
    print(f"{len(rsus)} RSU ({cfg.rsu.scope}): " + ", ".join(f"{r.rsu_id}={r.tls_id}" for r in rsus))

    traci.start(build_command(cfg, gui))
    summary = RunSummary()
    try:
        network = V2XNetwork(rsus, cfg.v2x.range_m)
        network.setup()
        assigner = EquipmentAssigner(cfg.v2x.penetration, cfg.simulation.seed, cfg.v2x.v2x_type)
        viz = V2XViz(rsus, cfg.v2x.range_m, cfg.viz) if gui else None
        if viz:
            viz.setup()

        while traci.simulation.getTime() < cfg.simulation.end_s and traci.simulation.getMinExpectedNumber() > 0:
            traci.simulationStep()
            departed = traci.simulation.getDepartedIDList()
            arrived = traci.simulation.getArrivedIDList()
            assigner.on_departed(departed)
            assigner.on_arrived(arrived)

            coverage = network.coverage(assigner.equipped)
            serving = assign_to_nearest(coverage, network.rsu_positions)
            if viz:
                states = {veh_id: classify(True, serving.get(veh_id)) for veh_id in assigner.equipped}
                viz.update(coverage, serving, states)
                viz.forget(list(arrived))

            summary.steps += 1
            summary.equipped_total += sum(1 for v in departed if v in assigner.equipped)
            summary.served_vehicle_steps += len(serving)
            summary.max_served = max(summary.max_served, len(serving))
    finally:
        traci.close()
    return summary


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="V2X/GLOSA szimuláció futtatása")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--gui", action="store_true", help="sumo-gui a fej nélküli sumo helyett")
    parser.add_argument("--penetration", type=float, help="felülírja: v2x.penetration")
    parser.add_argument("--range", type=float, dest="range_m", help="felülírja: v2x.range_m")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    cfg = load_config(args.config)
    if args.penetration is not None:
        cfg = dataclasses.replace(cfg, v2x=dataclasses.replace(cfg.v2x, penetration=args.penetration))
    if args.range_m is not None:
        cfg = dataclasses.replace(cfg, v2x=dataclasses.replace(cfg.v2x, range_m=args.range_m))
    summary = run(cfg, args.gui)
    print(
        f"Lépések: {summary.steps} | V2X-es jármű: {summary.equipped_total} | "
        f"egyszerre kiszolgált max.: {summary.max_served} | "
        f"átlagosan kiszolgált / lépés: {summary.served_vehicle_steps / max(summary.steps, 1):.1f}"
    )


if __name__ == "__main__":
    main()
