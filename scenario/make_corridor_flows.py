"""Folyosó-flow-k generálása: a megadott utca két végpontja között mindkét irányba.

A folyosó végeit a hálózatból keressük meg utcanév alapján (netconvert --output.street-names),
így az OSM-azonosítók változása esetén sem kell kézzel élazonosítót javítani.

Futtatás (a build_network.sh hívja):
    python make_corridor_flows.py --net debrecen.net.xml --street "Füredi út" -o corridor.rou.xml
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from xml.sax.saxutils import quoteattr

import sumolib

DEFAULT_BEGIN_S = 0
DEFAULT_END_S = 1800
DEFAULT_VEHS_PER_HOUR = 400  # irányonként
VEHICLE_TYPE = "mixed"  # a vtypes.add.xml-beli eloszlás


@dataclass(frozen=True)
class CorridorEnds:
    """Egy irány első és utolsó éle."""

    direction: str
    from_edge: str
    to_edge: str


def find_corridor_ends(net: sumolib.net.Net, street: str) -> list[CorridorEnds]:
    """Az utca keleti/nyugati irányú éleiből kiválasztja a legszélső kezdő- és végélt.

    A Füredi út nagyjából kelet–nyugati, ezért az x koordináta szerint rendezünk.
    """
    edges = [e for e in net.getEdges() if e.getName() == street]
    if not edges:
        raise SystemExit(f"Nincs '{street}' nevű él a hálózatban (kell: --output.street-names)")

    def from_x(edge: sumolib.net.edge.Edge) -> float:
        return edge.getFromNode().getCoord()[0]

    def to_x(edge: sumolib.net.edge.Edge) -> float:
        return edge.getToNode().getCoord()[0]

    eastbound = [e for e in edges if to_x(e) > from_x(e)]
    westbound = [e for e in edges if to_x(e) < from_x(e)]
    return [
        CorridorEnds("EB", min(eastbound, key=from_x).getID(), max(eastbound, key=to_x).getID()),
        CorridorEnds("WB", max(westbound, key=from_x).getID(), min(westbound, key=to_x).getID()),
    ]


def write_flows(path: str, ends: list[CorridorEnds], begin: int, end: int, vehs_per_hour: int) -> None:
    """Route-fájl írása irányonként egy flow-val; az útvonalat a SUMO számolja (from/to)."""
    with open(path, "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n')
        f.write("<!-- generálta: scenario/make_corridor_flows.py -->\n")
        f.write("<routes>\n")
        for e in ends:
            f.write(
                f'    <flow id="corridor_{e.direction}" type="{VEHICLE_TYPE}" begin="{begin}" end="{end}" '
                f"from={quoteattr(e.from_edge)} to={quoteattr(e.to_edge)} vehsPerHour=\"{vehs_per_hour}\" "
                'departLane="best" departSpeed="max"/>\n'
            )
        f.write("</routes>\n")


def write_edge_selection(path: str, net: sumolib.net.Net, street: str) -> None:
    """A folyosó éleinek listája SUMO-kijelölésformátumban (edge:ID), pl. az FCD-kimenet szűréséhez."""
    with open(path, "w", encoding="utf-8") as f:
        for edge in sorted(e.getID() for e in net.getEdges() if e.getName() == street):
            f.write(f"edge:{edge}\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--net", required=True)
    parser.add_argument("--street", required=True)
    parser.add_argument("-o", "--output", required=True)
    parser.add_argument("--edges-output", help="a folyosó éleinek listája (edge:ID soronként)")
    parser.add_argument("--begin", type=int, default=DEFAULT_BEGIN_S)
    parser.add_argument("--end", type=int, default=DEFAULT_END_S)
    parser.add_argument("--vehs-per-hour", type=int, default=DEFAULT_VEHS_PER_HOUR)
    args = parser.parse_args()

    net = sumolib.net.readNet(args.net)
    ends = find_corridor_ends(net, args.street)
    write_flows(args.output, ends, args.begin, args.end, args.vehs_per_hour)
    if args.edges_output:
        write_edge_selection(args.edges_output, net, args.street)
    for e in ends:
        print(f"{e.direction}: {e.from_edge} -> {e.to_edge}")


if __name__ == "__main__":
    main()
