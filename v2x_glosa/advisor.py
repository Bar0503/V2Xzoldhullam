"""A GLOSA-ajánlás kiszámítása és alkalmazása a kiszolgált V2X-es járművekre (TraCI-oldal).

Csak az a jármű kap ajánlást, amelynek a következő lámpája éppen a kiszolgáló RSU lámpája:
az RSU csak a saját csomópontjáról sugároz információt.
"""

from __future__ import annotations

import contextlib
from collections.abc import Iterable
from typing import NamedTuple

from v2x_glosa.config import GlosaConfig
from v2x_glosa.glosa import Advice, GreenWindow, apply_queue, decide
from v2x_glosa.rsu import Rsu
from v2x_glosa.signal_timing import SignalTiming
from v2x_glosa.sim import traci
from v2x_glosa.v2x import MessageChannel

RELEASE_SPEED = -1.0  # setSpeed(-1): a vezérlés visszaadása a SUMO vezetőmodelljének


class UpcomingTls(NamedTuple):
    tls_id: str
    link_index: int
    distance_m: float


def shift_windows(windows: list[GreenWindow], delay_s: float) -> list[GreenWindow]:
    """A késve érkezett (és nem korrigált) lámpainformáció: minden ablak `delay_s`-mal később."""
    if delay_s <= 0:
        return windows
    return [GreenWindow(w.start + delay_s, w.end + delay_s) for w in windows]


def upcoming_tls(vehicle_ids: Iterable[str]) -> dict[str, UpcomingTls | None]:
    """Járművenként a következő lámpa (getNextTLS első eleme), egyetlen lekérdezéssel."""
    result: dict[str, UpcomingTls | None] = {}
    for veh_id in vehicle_ids:
        nxt = traci.vehicle.getNextTLS(veh_id)  # [(tlsID, linkIndex, távolság, állapot), ...]
        result[veh_id] = UpcomingTls(nxt[0][0], nxt[0][1], nxt[0][2]) if nxt else None
    return result


class GlosaAdvisor:
    def __init__(self, rsus: list[Rsu], cfg: GlosaConfig, channel: MessageChannel | None = None) -> None:
        self._cfg = cfg
        self._channel = channel or MessageChannel(packet_loss=0.0, delay_s=0.0, seed=0)
        self.rsu_tls = {r.rsu_id: r.tls_id for r in rsus}
        self._timing: dict[str, SignalTiming] = {}
        self._commanded: dict[str, float] = {}  # jármű -> utoljára kiadott célsebesség
        self._last_advice: dict[str, Advice] = {}  # csomagvesztéskor a jármű a legutóbbi ajánlást tartja

    def setup(self) -> None:
        for tls_id in set(self.rsu_tls.values()):
            self._timing[tls_id] = SignalTiming(tls_id)

    def step(self, serving: dict[str, str], upcoming: dict[str, UpcomingTls | None]) -> dict[str, Advice]:
        """Ajánlás minden kiszolgált járműnek; a többiektől visszavesszük a vezérlést."""
        advices: dict[str, Advice] = {}
        for veh_id, rsu_id in serving.items():
            if self._channel.delivered():
                advice = self._advise(veh_id, self.rsu_tls[rsu_id], upcoming.get(veh_id))
                if advice is None:
                    self._last_advice.pop(veh_id, None)
                else:
                    self._last_advice[veh_id] = advice
            else:
                advice = self._last_advice.get(veh_id)  # elveszett üzenet: a régi ajánlás érvényes
            if advice is not None:
                advices[veh_id] = advice
        for veh_id in list(self._last_advice):
            if veh_id not in serving:
                del self._last_advice[veh_id]  # elhagyta a hatótávot
        for veh_id in list(self._commanded):
            advice = advices.get(veh_id)
            if advice is None or advice.target_speed is None:
                self._release(veh_id)
        for veh_id, advice in advices.items():
            if advice.target_speed is not None:
                self._command(veh_id, advice.target_speed)
        return advices

    def forget(self, vehicle_ids: list[str]) -> None:
        for veh_id in vehicle_ids:
            self._commanded.pop(veh_id, None)
            self._last_advice.pop(veh_id, None)

    def _advise(self, veh_id: str, tls_id: str, nxt: UpcomingTls | None) -> Advice | None:
        if nxt is None or nxt.tls_id != tls_id:
            return None  # a következő lámpája nem ennek az RSU-nak a lámpája
        desired = traci.vehicle.getAllowedSpeed(veh_id)  # sávhatár × a jármű saját sebességszorzója
        lane_limit = desired / traci.vehicle.getSpeedFactor(veh_id)
        timing = self._timing[tls_id]
        windows = timing.windows(nxt.link_index, self._cfg.horizon_cycles)
        if self._cfg.use_queue:
            windows = apply_queue(windows, timing.queue_length(nxt.link_index), self._cfg.saturation_headway_s)
        return decide(
            nxt.distance_m,
            desired,
            v_min=self._cfg.min_speed,
            v_max=lane_limit * self._cfg.max_speed_factor,
            windows=shift_windows(windows, self._channel.delay_s),
        )

    def _command(self, veh_id: str, speed: float) -> None:
        previous = self._commanded.get(veh_id)
        if previous is None or abs(previous - speed) > self._cfg.speed_tolerance:
            traci.vehicle.setSpeed(veh_id, speed)  # a biztonságos követési távolságot a SUMO továbbra is tartja
            self._commanded[veh_id] = speed

    def _release(self, veh_id: str) -> None:
        del self._commanded[veh_id]
        # ha a jármű közben elhagyta a hálózatot (pl. teleportálás), nincs mit visszaadni
        with contextlib.suppress(traci.TraCIException):
            traci.vehicle.setSpeed(veh_id, RELEASE_SPEED)
