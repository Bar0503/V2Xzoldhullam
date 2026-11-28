"""A GLOSA-ajánlás kiszámítása és alkalmazása a kiszolgált V2X-es járművekre (TraCI-oldal).

Csak az a jármű kap ajánlást, amelynek a következő lámpája éppen a kiszolgáló RSU lámpája:
az RSU csak a saját csomópontjáról sugároz információt.
"""

from __future__ import annotations

import traci

from v2x_glosa.config import GlosaConfig
from v2x_glosa.glosa import Advice, decide
from v2x_glosa.rsu import Rsu
from v2x_glosa.signal_timing import SignalTiming

RELEASE_SPEED = -1.0  # setSpeed(-1): a vezérlés visszaadása a SUMO vezetőmodelljének


class GlosaAdvisor:
    def __init__(self, rsus: list[Rsu], cfg: GlosaConfig) -> None:
        self._cfg = cfg
        self._rsu_tls = {r.rsu_id: r.tls_id for r in rsus}
        self._timing: dict[str, SignalTiming] = {}
        self._commanded: dict[str, float] = {}  # jármű -> utoljára kiadott célsebesség

    def setup(self) -> None:
        for tls_id in set(self._rsu_tls.values()):
            self._timing[tls_id] = SignalTiming(tls_id)

    def step(self, serving: dict[str, str]) -> dict[str, Advice]:
        """Ajánlás minden kiszolgált járműnek; a többiektől visszavesszük a vezérlést."""
        advices: dict[str, Advice] = {}
        for veh_id, rsu_id in serving.items():
            advice = self._advise(veh_id, self._rsu_tls[rsu_id])
            if advice is not None:
                advices[veh_id] = advice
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

    def _advise(self, veh_id: str, tls_id: str) -> Advice | None:
        upcoming = traci.vehicle.getNextTLS(veh_id)  # [(tlsID, linkIndex, távolság, állapot), ...]
        if not upcoming or upcoming[0][0] != tls_id:
            return None  # a következő lámpája nem ennek az RSU-nak a lámpája
        _, link_index, distance_m, _ = upcoming[0]
        desired = traci.vehicle.getAllowedSpeed(veh_id)  # sávhatár × a jármű saját sebességszorzója
        lane_limit = desired / traci.vehicle.getSpeedFactor(veh_id)
        windows = self._timing[tls_id].windows(link_index, self._cfg.horizon_cycles)
        return decide(
            distance_m,
            desired,
            v_min=self._cfg.min_speed,
            v_max=lane_limit * self._cfg.max_speed_factor,
            windows=windows,
        )

    def _command(self, veh_id: str, speed: float) -> None:
        previous = self._commanded.get(veh_id)
        if previous is None or abs(previous - speed) > self._cfg.speed_tolerance:
            traci.vehicle.setSpeed(veh_id, speed)  # a biztonságos követési távolságot a SUMO továbbra is tartja
            self._commanded[veh_id] = speed

    def _release(self, veh_id: str) -> None:
        del self._commanded[veh_id]
        try:
            traci.vehicle.setSpeed(veh_id, RELEASE_SPEED)
        except traci.TraCIException:
            pass  # a jármű közben elhagyta a hálózatot (pl. teleportálás)
