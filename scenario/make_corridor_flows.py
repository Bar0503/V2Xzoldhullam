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
    eb_first, eb_last = min(eastbound, key=from_x), max(eastbound, key=to_x)
    wb_first, wb_last = max(westbound, key=from_x), min(westbound, key=to_x)
    # Ha az utca egy lámpás csomópontnál kezdődik/végződik, a flow-t egy éllel túlvisszük rajta,
    # különben a jármű a szélső lámpákon nem halad át (az utca a csomópont után más néven folytatódik).
    return [
        CorridorEnds(
            "EB",
            extend_before(eb_first, key=from_x, westward=True).getID(),
            extend_after(eb_last, key=to_x, eastward=True).getID(),
        ),
        CorridorEnds(
            "WB",
            extend_before(wb_first, key=from_x, westward=False).getID(),
            extend_after(wb_last, key=to_x, eastward=False).getID(),
        ),
    ]


def is_signal(node: sumolib.net.node.Node) -> bool:
    return node.getType() == "traffic_light"


def extend_before(edge: sumolib.net.edge.Edge, key, westward: bool) -> sumolib.net.edge.Edge:
    """Ha az él lámpás csomópontból indul, a csomópontba a folyosó irányából (legszélsőbb) befutó él."""
    node = edge.getFromNode()
    if not is_signal(node):
        return edge
    incoming = [e for e in node.getIncoming() if e.getFromNode() != edge.getToNode()]
    pick = min if westward else max
    return pick(incoming, key=key) if incoming else edge


def extend_after(edge: sumolib.net.edge.Edge, key, eastward: bool) -> sumolib.net.edge.Edge:
    """Ha az él lámpás csomópontba fut, a csomópontból a folyosó irányában (legszélsőbb) kifutó él."""
    node = edge.getToNode()
    if not is_signal(node):
        return edge
    outgoing = [e for e in node.getOutgoing() if e.getToNode() != edge.getFromNode()]
    pick = max if eastward else min
    return pick(outgoing, key=key) if outgoing else edge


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


def write_edge_selection(path: str, net: sumolib.net.Net, street: str, ends: list[CorridorEnds]) -> None:
    """A folyosó éleinek listája SUMO-kijelölésformátumban (edge:ID), pl. az FCD-kimenet szűréséhez.

    Az utca élein felül a flow-k végpontjait is tartalmazza (a szélső lámpákon túli hosszabbítást).
    """
    edges = {e.getID() for e in net.getEdges() if e.getName() == street}
    edges |= {end.from_edge for end in ends} | {end.to_edge for end in ends}
    with open(path, "w", encoding="utf-8") as f:
        for edge in sorted(edges):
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
        write_edge_selection(args.edges_output, net, args.street, ends)
    for e in ends:
        print(f"{e.direction}: {e.from_edge} -> {e.to_edge}")


if __name__ == "__main__":
    main()
