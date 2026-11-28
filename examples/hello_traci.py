"""M0 – TraCI „hello world”: 100 szimulációs lépés a SUMO beépített „cross” példáján.

Futtatás (WSL terminál, aktivált venv, a repó gyökeréből):
    python examples/hello_traci.py          # fej nélkül (sumo)
    python examples/hello_traci.py --gui    # SUMO-GUI ablakkal (WSLg)
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import traci

# A SUMO_HOME-on belüli példa: egy lámpás négyágú kereszteződés (0,2 s-os lépésköz).
EXAMPLE_CONFIG = Path("tools") / "game" / "cross.sumocfg"
DEFAULT_STEPS = 100
SEED = 42
PRINT_EVERY = 10  # ennyi lépésenként írunk ki egy sort
GUI_DELAY_MS = 100  # GUI-ban lépésenkénti késleltetés, hogy szemmel követhető legyen


def example_config() -> Path:
    """A példa .sumocfg teljes útja a SUMO_HOME alapján."""
    sumo_home = os.environ.get("SUMO_HOME")
    if not sumo_home:
        sys.exit("A SUMO_HOME nincs beállítva. Aktiváld a venv-et: source .venv/bin/activate")
    config = Path(sumo_home) / EXAMPLE_CONFIG
    if not config.is_file():
        sys.exit(f"Nem található a példa: {config}")
    return config


def build_command(gui: bool) -> list[str]:
    """A SUMO indítóparancsa; a GUI és a fej nélküli futás csak a binárisban és a GUI-opciókban tér el."""
    binary = "sumo-gui" if gui else "sumo"
    cmd = [binary, "-c", str(example_config()), "--seed", str(SEED), "--no-step-log"]
    if gui:
        cmd += ["--start", "--quit-on-end", "--delay", str(GUI_DELAY_MS)]
    return cmd


def main() -> None:
    parser = argparse.ArgumentParser(description="TraCI hello world a SUMO 'cross' példáján")
    parser.add_argument("--gui", action="store_true", help="sumo-gui indítása sumo helyett")
    parser.add_argument("--steps", type=int, default=DEFAULT_STEPS, help="szimulációs lépések száma")
    args = parser.parse_args()

    traci.start(build_command(args.gui))
    try:
        api_version, sumo_version = traci.getVersion()
        print(f"Kapcsolódva: {sumo_version} (TraCI API {api_version})")

        for step in range(args.steps):
            traci.simulationStep()
            if step % PRINT_EVERY == 0:
                sim_time = traci.simulation.getTime()
                vehicle_count = traci.vehicle.getIDCount()
                print(f"lépés {step:3d} | t = {sim_time:5.1f} s | járművek a hálózaton: {vehicle_count}")
                # A lámpa állapota és a váltásig hátralévő idő: ez a GLOSA két alapbemenete (M3).
                for tls_id in traci.trafficlight.getIDList():
                    state = traci.trafficlight.getRedYellowGreenState(tls_id)
                    time_to_switch = traci.trafficlight.getNextSwitch(tls_id) - sim_time
                    print(f"         lámpa {tls_id}: {state} | váltás {time_to_switch:4.1f} s múlva")
    finally:
        traci.close()


if __name__ == "__main__":
    main()
