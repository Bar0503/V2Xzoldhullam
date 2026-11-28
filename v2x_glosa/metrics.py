"""Mérőszámok a folyosó járműveire.

Források:
- SUMO tripinfo (+ emissions eszköz): megállások, várakozás, menetidő, időveszteség, CO₂, üzemanyag
- SUMO FCD (a folyosó éleire szűrve, gyorsulással): kényelem = a gyorsulás szórása
- saját, TraCI-ból: zöldre érkezés aránya (a lámpa előtti `approach_m` méteren nem állt meg)
"""

from __future__ import annotations

import json
import statistics
import xml.etree.ElementTree as ET
from collections import defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path

import traci

MG_PER_G = 1000.0
M_PER_KM = 1000.0
KM_PER_100KM = 100.0


@dataclass(frozen=True)
class Passage:
    """Egy jármű áthaladása egy lámpán."""

    vehicle_id: str
    tls_id: str
    stopped: bool  # megállt-e a lámpa előtti közelítő szakaszon


class PassageTracker:
    """Tiszta állapotgép: lépésenként megkapja a jármű következő lámpáját, és jelzi, ha áthaladt rajta."""

    def __init__(self, tls_ids: set[str], approach_m: float, stop_speed: float) -> None:
        self._tls_ids = tls_ids
        self._approach_m = approach_m
        self._stop_speed = stop_speed
        self._current: dict[str, tuple[str | None, bool]] = {}  # jármű -> (következő lámpa, megállt-e már)

    def update(self, veh_id: str, next_tls: str | None, distance_m: float, speed: float) -> Passage | None:
        previous_tls, stopped = self._current.get(veh_id, (None, False))
        passage = None
        if next_tls != previous_tls:
            if previous_tls in self._tls_ids:
                passage = Passage(veh_id, previous_tls, stopped)
            stopped = False
        if next_tls in self._tls_ids and distance_m <= self._approach_m and speed < self._stop_speed:
            stopped = True
        self._current[veh_id] = (next_tls, stopped)
        return passage

    def forget(self, veh_id: str) -> None:
        """Célba érkezett jármű: egy félbemaradt közelítést nem számolunk."""
        self._current.pop(veh_id, None)


class GreenArrivalCollector:
    """A PassageTracker etetése TraCI-ból, csak a folyosó járműveire."""

    def __init__(self, tls_ids: set[str], prefix: str, approach_m: float, stop_speed: float) -> None:
        self._prefix = prefix
        self._tracker = PassageTracker(tls_ids, approach_m, stop_speed)
        self._active: set[str] = set()
        self.passages: list[Passage] = []

    def step(self, departed: list[str], arrived: list[str]) -> None:
        self._active.update(v for v in departed if v.startswith(self._prefix))
        for veh_id in arrived:
            if veh_id in self._active:
                self._active.discard(veh_id)
                self._tracker.forget(veh_id)
        for veh_id in self._active:
            upcoming = traci.vehicle.getNextTLS(veh_id)
            next_tls, distance = (upcoming[0][0], upcoming[0][2]) if upcoming else (None, 0.0)
            passage = self._tracker.update(veh_id, next_tls, distance, traci.vehicle.getSpeed(veh_id))
            if passage:
                self.passages.append(passage)


@dataclass(frozen=True)
class RunMetrics:
    vehicles: int
    stops_per_vehicle: float
    waiting_time_s: float
    travel_time_s: float
    time_loss_s: float
    co2_g_per_km: float
    fuel_l_per_100km: float
    accel_std_ms2: float
    green_arrival_rate: float
    passages: int

    def to_json(self, path: Path) -> None:
        path.write_text(json.dumps(asdict(self), indent=2, ensure_ascii=False), encoding="utf-8")


def summarize_tripinfo(path: Path, prefix: str, fuel_density_g_per_l: float) -> dict[str, float]:
    """A folyosó járműveinek átlagai a tripinfo-ból. A SUMO 1.28 a CO2_abs-t és a fuel_abs-t mg-ban adja."""
    rows = [t for t in ET.parse(path).getroot().iter("tripinfo") if t.get("id", "").startswith(prefix)]
    if not rows:
        raise ValueError(f"Nincs '{prefix}' kezdetű jármű a tripinfo-ban: {path}")

    def mean(values: list[float]) -> float:
        return statistics.fmean(values)

    def per_km(t: ET.Element, attr: str) -> float:
        emissions = t.find("emissions")
        if emissions is None:
            raise ValueError("Hiányzó emissziós adat: kell a --device.emissions.probability 1")
        return float(emissions.get(attr)) / MG_PER_G / (float(t.get("routeLength")) / M_PER_KM)

    return {
        "vehicles": len(rows),
        "stops_per_vehicle": mean([int(t.get("waitingCount")) for t in rows]),
        "waiting_time_s": mean([float(t.get("waitingTime")) for t in rows]),
        "travel_time_s": mean([float(t.get("duration")) for t in rows]),
        "time_loss_s": mean([float(t.get("timeLoss")) for t in rows]),
        "co2_g_per_km": mean([per_km(t, "CO2_abs") for t in rows]),
        "fuel_l_per_100km": mean([per_km(t, "fuel_abs") / fuel_density_g_per_l * KM_PER_100KM for t in rows]),
    }


def mean_accel_std(fcd_path: Path, prefix: str) -> float:
    """Járművenként a gyorsulás szórása a folyosón (FCD), ezek átlaga. Nagyobb érték = rángatósabb menet."""
    samples: dict[str, list[float]] = defaultdict(list)
    for _, elem in ET.iterparse(fcd_path, events=("end",)):
        if elem.tag == "vehicle":
            veh_id = elem.get("id", "")
            if veh_id.startswith(prefix):
                samples[veh_id].append(float(elem.get("acceleration", "0")))
        elif elem.tag == "timestep":
            elem.clear()  # memóriatakarékos olvasás
    stds = [statistics.pstdev(v) for v in samples.values() if len(v) > 1]
    return statistics.fmean(stds) if stds else 0.0


def green_arrival_rate(passages: list[Passage]) -> float:
    return sum(not p.stopped for p in passages) / len(passages) if passages else 0.0
