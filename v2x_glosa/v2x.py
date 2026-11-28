"""Geometriai V2X-modell: járművek felszerelése és az RSU-k hatótávján belüli járművek felismerése.

A felismeréshez context subscription-t használunk: minden RSU helyére egy (láthatatlan) POI kerül,
és a SUMO lépésenként visszaadja a POI körüli `range_m` sugarú körben lévő járműveket a pozíciójukkal.
Így nem kell minden lépésben minden jármű pozícióját egyenként lekérdezni.
"""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Iterable
from enum import Enum

from v2x_glosa.sim import traci
import traci.constants as tc

from v2x_glosa.rsu import Point, Rsu

POI_PREFIX = "v2x_poi_"
INVISIBLE: tuple[int, int, int, int] = (0, 0, 0, 0)

# rsu_id -> {jármű_id: (x, y)}
Coverage = dict[str, dict[str, Point]]


class V2XState(Enum):
    """A jármű kommunikációs állapota (M3-ban a GLOSA-állapotokkal bővül)."""

    NON_V2X = "nem V2X"
    OUT_OF_RANGE = "V2X, hatótávon kívül"
    IN_RANGE = "V2X, hatótávon belül"


def classify(is_v2x: bool, serving_rsu: str | None) -> V2XState:
    """Állapot a felszereltség és a kiszolgáló RSU alapján (tiszta függvény)."""
    if not is_v2x:
        return V2XState.NON_V2X
    return V2XState.IN_RANGE if serving_rsu is not None else V2XState.OUT_OF_RANGE


def assign_to_nearest(coverage: Coverage, rsu_positions: dict[str, Point]) -> dict[str, str]:
    """Ha egy jármű több kör metszetében van, a legközelebbi RSU szolgálja ki. Eredmény: jármű -> RSU."""
    best: dict[str, tuple[float, str]] = {}
    for rsu_id, vehicles in coverage.items():
        rsu_pos = rsu_positions[rsu_id]
        for veh_id, veh_pos in vehicles.items():
            dist = math.dist(rsu_pos, veh_pos)
            if veh_id not in best or dist < best[veh_id][0]:
                best[veh_id] = (dist, rsu_id)
    return {veh_id: rsu_id for veh_id, (_, rsu_id) in best.items()}


def assign_serving(
    coverage: Coverage,
    rsu_positions: dict[str, Point],
    rsu_tls: dict[str, str],
    next_tls: dict[str, str | None],
) -> dict[str, str]:
    """Kiszolgáló RSU járművenként: a következő lámpájához tartozó RSU, ha annak a körében van, különben a legközelebbi.

    Átfedő köröknél (a Füredi úton 250 m-es lámpaköz, 200 m-es hatótáv) a legközelebbi RSU gyakran
    a már elhagyott lámpáé; annak az információja a jármű számára haszontalan.
    """
    serving = assign_to_nearest(coverage, rsu_positions)
    for rsu_id, vehicles in coverage.items():
        for veh_id in vehicles:
            if next_tls.get(veh_id) == rsu_tls[rsu_id]:
                serving[veh_id] = rsu_id
    return serving


class MessageChannel:
    """Zavart kommunikáció: üzenetenkénti csomagvesztés és fix késleltetés (seed-elt, determinisztikus).

    Késleltetés: az RSU üzenete „a váltás X s múlva” formában utazik. Ha `delay_s` másodperc alatt ér
    célba, és a jármű nem korrigál, akkor a zöld ablakokat `delay_s`-mal későbbre várja (naiv vevő).
    """

    def __init__(self, packet_loss: float, delay_s: float, seed: int) -> None:
        self._packet_loss = packet_loss
        self.delay_s = delay_s
        self._rng = random.Random(seed)

    def delivered(self) -> bool:
        """Megérkezett-e a mostani üzenet. Veszteség nélkül nem húz véletlenszámot (a sorozat stabil)."""
        return self._packet_loss <= 0.0 or self._rng.random() >= self._packet_loss


class EquipmentAssigner:
    """Induláskor eldönti, V2X-es-e a jármű (seed-elt véletlen), és V2X-es típusra állítja."""

    def __init__(
        self,
        penetration: float,
        seed: int,
        v2x_type: str,
        set_type: Callable[[str, str], None] = traci.vehicle.setType,
    ) -> None:
        self._penetration = penetration
        self._rng = random.Random(seed)  # saját példány: más véletlenhasználat nem zavarja a sorrendet
        self._v2x_type = v2x_type
        self._set_type = set_type
        self.equipped: set[str] = set()

    def on_departed(self, vehicle_ids: Iterable[str]) -> None:
        for veh_id in vehicle_ids:
            if self._rng.random() < self._penetration:
                self._set_type(veh_id, self._v2x_type)
                self.equipped.add(veh_id)

    def on_arrived(self, vehicle_ids: Iterable[str]) -> None:
        self.equipped.difference_update(vehicle_ids)


class V2XNetwork:
    """Az RSU-k hatótávja a SUMO-ban: POI-k + context subscription."""

    def __init__(self, rsus: list[Rsu], range_m: float) -> None:
        self._rsus = rsus
        self._range_m = range_m
        self.rsu_positions: dict[str, Point] = {r.rsu_id: r.position for r in rsus}

    def setup(self) -> None:
        for rsu in self._rsus:
            poi_id = POI_PREFIX + rsu.rsu_id
            traci.poi.add(poi_id, rsu.x, rsu.y, INVISIBLE)
            traci.poi.subscribeContext(poi_id, tc.CMD_GET_VEHICLE_VARIABLE, self._range_m, [tc.VAR_POSITION])

    def coverage(self, equipped: set[str]) -> Coverage:
        """RSU-nként a hatótávon belüli, felszerelt járművek pozíciója."""
        result: Coverage = {}
        for rsu in self._rsus:
            raw = traci.poi.getContextSubscriptionResults(POI_PREFIX + rsu.rsu_id) or {}
            result[rsu.rsu_id] = {
                veh_id: values[tc.VAR_POSITION] for veh_id, values in raw.items() if veh_id in equipped
            }
        return result
