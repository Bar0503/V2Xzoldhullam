"""Útmenti egységek (RSU) elhelyezése a lámpás csomópontoknál.

A hálózatot a sumolib olvassa (TraCI nélkül), így az elhelyezés futó szimuláció nélkül is tesztelhető.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import sumolib

Point = tuple[float, float]


@dataclass(frozen=True)
class Rsu:
    """Egy RSU: melyik lámpához tartozik, és hol áll (hálózati x/y koordináta, méter)."""

    rsu_id: str
    tls_id: str
    x: float
    y: float

    @property
    def position(self) -> Point:
        return (self.x, self.y)


def centroid(points: list[Point]) -> Point:
    """Pontok számtani közepe. Összevont lámpánál (tls.join) több csomópontot vezérel egy program."""
    if not points:
        raise ValueError("Üres pontlista")
    return (sum(p[0] for p in points) / len(points), sum(p[1] for p in points) / len(points))


def is_selected(street_names: set[str], scope: str, corridor_street: str) -> bool:
    """Kap-e RSU-t a lámpa: 'all' esetén mindig, 'corridor' esetén ha a folyosó utcája befut a csomópontba."""
    return scope == "all" or corridor_street in street_names


def place_rsus(net_file: Path, scope: str, corridor_street: str) -> list[Rsu]:
    """RSU minden kiválasztott lámpánál, a vezérelt csomópontok középpontjában."""
    net = sumolib.net.readNet(str(net_file), withPrograms=True)
    rsus: list[Rsu] = []
    for tls in sorted(net.getTrafficLights(), key=lambda t: t.getID()):
        connections = tls.getConnections()  # (bejövő sáv, kimenő sáv, link-index)
        street_names = {conn[0].getEdge().getName() for conn in connections}
        if not is_selected(street_names, scope, corridor_street):
            continue
        nodes = {conn[0].getEdge().getToNode() for conn in connections}
        x, y = centroid([node.getCoord() for node in nodes])
        rsus.append(Rsu(rsu_id=f"RSU-{len(rsus) + 1}", tls_id=tls.getID(), x=x, y=y))
    return rsus
