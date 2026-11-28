"""SUMO-GUI megjelenítés TraCI-ból: RSU-hatótávkörök, kommunikációs vonalak, járműszínek.

Csak GUI-s futásnál példányosítjuk; a mérő futás ugyanazt a logikát használja rajzolás nélkül.
"""

from __future__ import annotations

import math

from v2x_glosa.sim import traci

from v2x_glosa.config import Color, VizConfig
from v2x_glosa.glosa import Advice, GlosaState
from v2x_glosa.rsu import Point, Rsu
from v2x_glosa.v2x import Coverage, V2XState

CIRCLE_PREFIX = "rsu_circle_"
LINE_PREFIX = "v2x_line_"
MS_TO_KMH = 3.6

# A jármű megjelenített állapota: kommunikációs állapot, vagy ha van ajánlás, a GLOSA-állapot
DisplayState = V2XState | GlosaState


def circle_shape(center: Point, radius: float, points: int) -> list[Point]:
    """Kör közelítése szabályos sokszöggel (tiszta függvény)."""
    cx, cy = center
    return [
        (cx + radius * math.cos(2 * math.pi * i / points), cy + radius * math.sin(2 * math.pi * i / points))
        for i in range(points)
    ]


class V2XViz:
    def __init__(self, rsus: list[Rsu], range_m: float, cfg: VizConfig) -> None:
        self._rsus = rsus
        self._range_m = range_m
        self._cfg = cfg
        self._active: dict[str, bool] = {}  # rsu_id -> volt-e kiszolgált jármű az előző lépésben
        self._lines: set[str] = set()  # jármű-azonosítók, akikhez most vonal tartozik
        self._vehicle_state: dict[str, DisplayState] = {}
        self._state_colors: dict[DisplayState, Color] = {
            V2XState.NON_V2X: cfg.colors.non_v2x,
            V2XState.OUT_OF_RANGE: cfg.colors.v2x_out_of_range,
            V2XState.IN_RANGE: cfg.colors.v2x_in_range,
            GlosaState.PASS: cfg.colors.glosa_pass,
            GlosaState.ACCELERATE: cfg.colors.glosa_pass,
            GlosaState.SLOW_DOWN: cfg.colors.glosa_slow,
            GlosaState.STOP: cfg.colors.glosa_stop,
        }

    def setup(self) -> None:
        for rsu in self._rsus:
            traci.polygon.add(
                CIRCLE_PREFIX + rsu.rsu_id,
                circle_shape(rsu.position, self._range_m, self._cfg.circle_points),
                self._cfg.colors.rsu_idle,
                fill=True,
                polygonType=rsu.rsu_id,  # a GUI-ban típuscímkeként megjeleníthető
                layer=self._cfg.circle_layer,
            )
            self._active[rsu.rsu_id] = False

    def update(
        self,
        coverage: Coverage,
        serving: dict[str, str],
        states: dict[str, DisplayState],
        advices: dict[str, Advice],
    ) -> None:
        self._update_circles(coverage)
        self._update_lines(coverage, serving)
        self._update_vehicle_colors(states)
        self._update_parameters(advices)

    def forget(self, vehicle_ids: list[str]) -> None:
        """Célba ért járművek kivezetése a gyorsítótárakból (a vonalukat a következő update törli)."""
        for veh_id in vehicle_ids:
            self._vehicle_state.pop(veh_id, None)

    def _update_circles(self, coverage: Coverage) -> None:
        for rsu_id, vehicles in coverage.items():
            active = bool(vehicles)
            if active != self._active[rsu_id]:  # csak változáskor küldünk TraCI-parancsot
                color = self._cfg.colors.rsu_active if active else self._cfg.colors.rsu_idle
                traci.polygon.setColor(CIRCLE_PREFIX + rsu_id, color)
                self._active[rsu_id] = active

    def _update_lines(self, coverage: Coverage, serving: dict[str, str]) -> None:
        rsu_pos = {r.rsu_id: r.position for r in self._rsus}
        wanted: dict[str, list[Point]] = {
            veh_id: [rsu_pos[rsu_id], coverage[rsu_id][veh_id]] for veh_id, rsu_id in serving.items()
        }
        for veh_id in self._lines - wanted.keys():
            traci.polygon.remove(LINE_PREFIX + veh_id, layer=self._cfg.line_layer)
        for veh_id, shape in wanted.items():
            if veh_id in self._lines:
                traci.polygon.setShape(LINE_PREFIX + veh_id, shape)
            else:
                traci.polygon.add(
                    LINE_PREFIX + veh_id,
                    shape,
                    self._cfg.colors.comm_line,
                    fill=False,
                    layer=self._cfg.line_layer,
                    lineWidth=self._cfg.line_width,
                )
        self._lines = set(wanted)

    def _update_vehicle_colors(self, states: dict[str, DisplayState]) -> None:
        for veh_id, state in states.items():
            if self._vehicle_state.get(veh_id) != state:
                traci.vehicle.setColor(veh_id, self._state_colors[state])
                self._vehicle_state[veh_id] = state

    @staticmethod
    def _update_parameters(advices: dict[str, Advice]) -> None:
        """Az ajánlás a GUI-ban: jobb klikk a járműre → Show Parameter (glosa.*)."""
        for veh_id, advice in advices.items():
            target = "-" if advice.target_speed is None else f"{advice.target_speed * MS_TO_KMH:.0f}"
            window = "-" if advice.window is None else f"{advice.window.start:.0f}–{advice.window.end:.0f}"
            traci.vehicle.setParameter(veh_id, "glosa.state", advice.state.value)
            traci.vehicle.setParameter(veh_id, "glosa.target_kmh", target)
            traci.vehicle.setParameter(veh_id, "glosa.green_window_s", window)
