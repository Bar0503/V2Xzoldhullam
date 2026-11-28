"""Lámpaprogram → zöld ablakok egy adott jelzőfej-indexre (link index).

A `green_windows` tiszta függvény; a `SignalTiming` osztály olvassa ki TraCI-n keresztül
a programot (egyszer, mert fix idejű) és lépésenként az aktuális fázist.
"""

from __future__ import annotations

from v2x_glosa.sim import traci

from v2x_glosa.glosa import GreenWindow

GREEN_STATES = frozenset("Gg")  # G: elsőbbséggel zöld, g: zöld, de elsőbbséget kell adni


def green_windows(
    phase_states: list[str],
    durations: list[float],
    current_phase: int,
    remaining_s: float,
    link_index: int,
    horizon_s: float,
) -> list[GreenWindow]:
    """A link zöld ablakai most-tól `horizon_s` másodpercig.

    phase_states: fázisonként az állapotsztring (pl. "GGrrGGrr"), egy karakter = egy link
    durations:    fázisonkénti időtartam (s)
    current_phase, remaining_s: az aktuális fázis indexe és a váltásig hátralévő idő
    A sárgát nem zöldnek vesszük (óvatos). A horizont végén nyitva maradó ablak vége = horizont.
    """
    if sum(durations) <= 0:
        raise ValueError("A fázisidők összege pozitív legyen")
    windows: list[GreenWindow] = []
    t = 0.0
    start: float | None = None
    phase, duration = current_phase, remaining_s
    while t < horizon_s:
        is_green = phase_states[phase][link_index] in GREEN_STATES
        if is_green and start is None:
            start = t
        elif not is_green and start is not None:
            windows.append(GreenWindow(start, t))
            start = None
        t += duration
        phase = (phase + 1) % len(phase_states)
        duration = durations[phase]
    if start is not None:
        windows.append(GreenWindow(start, t))
    return windows


class SignalTiming:
    """Egy lámpa programja (gyorsítótárazva) és az aktuális állapota."""

    def __init__(self, tls_id: str) -> None:
        self.tls_id = tls_id
        program_id = traci.trafficlight.getProgram(tls_id)
        logic = next(lg for lg in traci.trafficlight.getAllProgramLogics(tls_id) if lg.programID == program_id)
        self._states = [phase.state for phase in logic.phases]
        self._durations = [phase.duration for phase in logic.phases]
        self.cycle_s = sum(self._durations)
        # link-index -> a stopvonal előtti (bejövő) sáv; ezen mérjük a sort
        self._approach_lane = [links[0][0] if links else "" for links in traci.trafficlight.getControlledLinks(tls_id)]

    def queue_length(self, link_index: int) -> int:
        """Hány jármű áll (< 0,1 m/s) a link bejövő sávján, azaz a stopvonal előtti sorban."""
        lane = self._approach_lane[link_index]
        return traci.lane.getLastStepHaltingNumber(lane) if lane else 0

    def windows(self, link_index: int, horizon_cycles: float) -> list[GreenWindow]:
        now = traci.simulation.getTime()
        remaining = traci.trafficlight.getNextSwitch(self.tls_id) - now
        phase = traci.trafficlight.getPhase(self.tls_id)
        return green_windows(
            self._states, self._durations, phase, remaining, link_index, horizon_cycles * self.cycle_s
        )
