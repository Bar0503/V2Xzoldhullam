"""GLOSA-döntés (Green Light Optimal Speed Advisory), tiszta Python, TraCI nélkül.

Modell: a jármű a stopvonalig hátralévő `distance_m` utat állandó `u` sebességgel teszi meg,
így `distance_m / u` másodperc múlva ér oda. Egy [start, end] zöld ablakba akkor ér be, ha
    start <= distance_m / u <= end   <=>   distance_m / end <= u <= distance_m / start.
Ezt a sávot metsszük a megengedett [v_min, v_max] tartománnyal. Az első elérhető ablakot választjuk,
azon belül a lehető leggyorsabb sebességet (legrövidebb menetidő, a zöld elejére érkezés).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum


class GlosaState(Enum):
    PASS = "áthalad"  # a jármű saját tempójában is zöldben ér oda, nincs teendő
    ACCELERATE = "gyorsít"  # gyorsítással (legfeljebb v_max-ig) még a zöldben ér oda
    SLOW_DOWN = "lassít"  # lassan begördül, hogy a következő zöld elejére érjen
    STOP = "megáll"  # egyik ablak sem érhető el v_min és v_max között: nincs ajánlás


@dataclass(frozen=True)
class GreenWindow:
    """Zöld ablak a mostani pillanathoz képest, másodpercben (start = 0: most is zöld)."""

    start: float
    end: float


@dataclass(frozen=True)
class Advice:
    state: GlosaState
    target_speed: float | None  # m/s; None: nincs sebességparancs, a SUMO vezet
    window: GreenWindow | None  # a célzott zöld ablak


def apply_queue(windows: list[GreenWindow], queued_vehicles: int, headway_s: float) -> list[GreenWindow]:
    """Sorhossz-tudatos ablakok: a lámpa előtt álló sor feloldódási ideje a zöld elejéhez adódik.

    A sor `queued_vehicles` járműve zöldre váltáskor (vagy ha már zöld van, mostantól) `headway_s`
    másodpercenként hagyja el a stopvonalat, így a mi járművünk számára a zöld ennyivel később
    „kezdődik”. Az ablak vége nem változik; ha a sor az egész ablakot kitölti, az ablak kiesik.
    """
    if queued_vehicles <= 0:
        return windows
    discharge = queued_vehicles * headway_s
    shifted = [GreenWindow(w.start + discharge, w.end) for w in windows]
    return [w for w in shifted if w.start < w.end]


def speed_band(distance_m: float, window: GreenWindow, v_min: float, v_max: float) -> tuple[float, float]:
    """Az a [lo, hi] sebességsáv, amellyel a jármű az ablakon belül ér a stopvonalhoz."""
    hi = v_max if window.start <= 0 else min(v_max, distance_m / window.start)
    lo = max(v_min, distance_m / window.end) if window.end > 0 else math.inf
    return lo, hi


def decide(
    distance_m: float,
    desired_speed: float,
    v_min: float,
    v_max: float,
    windows: list[GreenWindow],
) -> Advice:
    """Sebességajánlás egy járműre.

    distance_m:     távolság a stopvonalig (m)
    desired_speed:  amivel a jármű magától haladna (sávhatár × saját sebességszorzó, m/s)
    v_min, v_max:   az ajánlható legkisebb és legnagyobb sebesség (m/s)
    windows:        a jármű sávjának zöld ablakai időrendben
    """
    # Egy „sietős” jármű (sebességszorzó > max_speed_factor) se számítson lassítandónak csak azért,
    # mert gyorsabban menne v_max-nál: a döntés szempontjából a saját tempója legfeljebb v_max.
    desired_speed = min(desired_speed, v_max)
    for window in windows:
        lo, hi = speed_band(distance_m, window, v_min, v_max)
        if lo > hi:
            continue  # ez az ablak nem érhető el, nézzük a következőt
        if lo <= desired_speed <= hi:
            return Advice(GlosaState.PASS, None, window)
        if desired_speed > hi:
            return Advice(GlosaState.SLOW_DOWN, hi, window)
        return Advice(GlosaState.ACCELERATE, hi, window)
    return Advice(GlosaState.STOP, None, None)
