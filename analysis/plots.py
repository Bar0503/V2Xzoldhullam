"""Eredményábrák (M6) egyetlen paranccsal: python analysis/plots.py

Bemenet: results/summary.csv (analysis/aggregate.py), valamint az output/ futásmappák
(tripinfo.xml, és a tér–idő ábrához kijelölt futások fcd.xml-je, lásd config/experiments.yaml: fcd_runs).
Kimenet: docs/media/fig_*.png
"""

from __future__ import annotations

import argparse
import xml.etree.ElementTree as ET
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
import sumolib  # noqa: E402
import yaml  # noqa: E402

# --- Egységes stílus (validált kategorikus paletta, világos felület) --------------------------
SURFACE = "#fcfcfb"
INK = "#0b0b0b"
INK_2 = "#52514e"
MUTED = "#898781"
GRID = "#e1e0d9"
AXIS = "#c3c2b7"
OWN = "#2a78d6"  # 1. slot, kék: saját GLOSA / V2X-es jármű
BUILTIN = "#eb6834"  # 2. slot, narancs: beépített device.glosa
PLAIN = "#1baf7a"  # 3. slot, türkizzöld: felszerelés nélküli jármű
SIGNAL_RED = "#d03b3b"
SIGNAL_YELLOW = "#fab219"
DPI = 200
LINE_W = 2.0
MARKER = 6

OUTPUT = Path("output")
SUMMARY = Path("results") / "summary.csv"
MEDIA = Path("docs") / "media"
NET = Path("scenario") / "debrecen.net.xml"
CORRIDOR_ROUTES = Path("scenario") / "corridor.rou.xml"
GREEN = frozenset("Gg")
MS_TO_KMH = 3.6
TS_WINDOW = (600.0, 1200.0)  # a tér–idő ábra időablaka (s)
TS_RUNS = {
    "0% V2X (alapeset)": OUTPUT / "S0/p0.00/s1",
    "100% saját GLOSA, v_min 3 m/s": OUTPUT / "S1_vmin3/p1.00_vmin3/s1",
}


def style() -> None:
    plt.rcParams.update(
        {
            "figure.facecolor": SURFACE,
            "axes.facecolor": SURFACE,
            "savefig.facecolor": SURFACE,
            "font.family": "sans-serif",
            "font.size": 10,
            "text.color": INK,
            "axes.labelcolor": INK_2,
            "axes.edgecolor": AXIS,
            "axes.titlesize": 11,
            "axes.titleweight": "bold",
            "axes.titlelocation": "left",
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "axes.axisbelow": True,
            "grid.color": GRID,
            "grid.linewidth": 0.8,
            "xtick.color": MUTED,
            "ytick.color": MUTED,
            "legend.frameon": False,
        }
    )


def save(fig: plt.Figure, name: str) -> Path:
    MEDIA.mkdir(parents=True, exist_ok=True)
    path = MEDIA / name
    fig.savefig(path, dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    print(f"Mentve: {path}")
    return path


# --- A folyosó geometriája: pozíció a keleti irányú útvonal mentén ------------------------------
@dataclass(frozen=True)
class Corridor:
    lane_offset: dict[str, float]  # sáv -> az útvonal elejétől mért távolság a sáv elején (m)
    stop_lines: list[tuple[float, str, int]]  # (pozíció, lámpa, link-index) a folyosó lámpáinál
    length: float


def corridor_eastbound(net_path: Path, routes_path: Path) -> Corridor:
    net = sumolib.net.readNet(str(net_path), withInternal=True)
    flow = next(f for f in ET.parse(routes_path).getroot().iter("flow") if f.get("id") == "corridor_EB")
    edges, _ = net.getShortestPath(net.getEdge(flow.get("from")), net.getEdge(flow.get("to")))
    lane_offset: dict[str, float] = {}
    stop_lines: list[tuple[float, str, int]] = []
    pos = 0.0
    for i, edge in enumerate(edges):
        for lane in edge.getLanes():
            lane_offset[lane.getID()] = pos
        pos += edge.getLength()
        if i + 1 < len(edges):
            connections = edge.getConnections(edges[i + 1])
            via_len = 0.0
            for conn in connections:
                via = conn.getViaLaneID()
                if via:
                    lane_offset[via] = pos
                    via_len = max(via_len, net.getLane(via).getLength())
            tls_conn = next((c for c in connections if c.getTLSID()), None)
            if tls_conn is not None:
                stop_lines.append((pos, tls_conn.getTLSID(), tls_conn.getTLLinkIndex()))
            pos += via_len
    return Corridor(lane_offset, stop_lines, pos)


def tls_programs(net_path: Path) -> dict[str, list[tuple[float, str]]]:
    """Lámpánként a (fázisidő, állapot) lista; minden program fix idejű, 0-s offsettel indul."""
    programs: dict[str, list[tuple[float, str]]] = {}
    for logic in ET.parse(net_path).getroot().iter("tlLogic"):
        programs[logic.get("id")] = [(float(p.get("duration")), p.get("state")) for p in logic.iter("phase")]
    return programs


def signal_intervals(
    program: list[tuple[float, str]], link: int, t0: float, t1: float
) -> list[tuple[float, float, str]]:
    """A link nem zöld szakaszai [t0, t1]-ben: (kezdet, vég, 'r' vagy 'y')."""
    cycle = sum(d for d, _ in program)
    out: list[tuple[float, float, str]] = []
    t = (t0 // cycle) * cycle
    while t < t1:
        for duration, state in program:
            char = state[link]
            if char not in GREEN:
                start, end = max(t, t0), min(t + duration, t1)
                if end > start:
                    out.append((start, end, "y" if char in "yY" else "r"))
            t += duration
    return out


def trajectories(fcd: Path, corridor: Corridor, prefix: str) -> dict[str, list[tuple[float, float, float]]]:
    """Járművenként (idő, pozíció, sebesség) a keleti irányú folyosón."""
    traj: dict[str, list[tuple[float, float, float]]] = defaultdict(list)
    time = 0.0
    for event, elem in ET.iterparse(fcd, events=("start", "end")):
        if event == "start" and elem.tag == "timestep":
            time = float(elem.get("time"))
        elif event == "end" and elem.tag == "vehicle":
            veh, lane = elem.get("id", ""), elem.get("lane", "")
            if veh.startswith(prefix) and lane in corridor.lane_offset:
                traj[veh].append((time, corridor.lane_offset[lane] + float(elem.get("pos")), float(elem.get("speed"))))
        elif event == "end" and elem.tag == "timestep":
            elem.clear()
    return traj


# --- 1. Tér–idő diagram -------------------------------------------------------------------------
def fig_space_time(corridor: Corridor, programs: dict[str, list[tuple[float, str]]]) -> Path:
    t0, t1 = TS_WINDOW
    fig, axes = plt.subplots(2, 1, figsize=(11, 8.5), sharex=True, sharey=True)
    for ax, (title, run) in zip(axes, TS_RUNS.items(), strict=True):
        for pos, tls, link in corridor.stop_lines:
            for start, end, kind in signal_intervals(programs[tls], link, t0, t1):
                color = SIGNAL_RED if kind == "r" else SIGNAL_YELLOW
                ax.plot([start, end], [pos, pos], color=color, linewidth=4, solid_capstyle="butt", zorder=3)
        for points in trajectories(run / "fcd.xml", corridor, "corridor_EB").values():
            pts = [(t, p) for t, p, _ in points if t0 <= t <= t1]
            if len(pts) > 1:
                ax.plot(*zip(*pts, strict=True), color=INK_2, linewidth=0.7, alpha=0.75, zorder=2)
        ax.set_title(title)
        ax.set_ylabel("Pozíció a Füredi úton, kelet felé (m)")
        ax.set_ylim(0, corridor.length)
        ax.set_xlim(t0, t1)
    axes[-1].set_xlabel("Szimulációs idő (s)")
    axes[0].plot([], [], color=INK_2, linewidth=1, label="jármű (keleti irány)")
    axes[0].plot([], [], color=SIGNAL_RED, linewidth=4, label="piros a stopvonalon")
    axes[0].plot([], [], color=SIGNAL_YELLOW, linewidth=4, label="sárga")
    axes[0].legend(loc="upper left", bbox_to_anchor=(0, 1.16), ncol=3)
    fig.suptitle("Tér–idő diagram: a lépcsős (megálló) pályákból GLOSA-val sima, begördülő vonalak lesznek",
                 x=0.01, ha="left", y=1.02, fontsize=12, fontweight="bold")  # fmt: skip
    return save(fig, "fig_ter_ido.png")


# --- 2. Penetrációs görbék (megállás, várakozás, CO2) ----------------------------------------------
SERIES = [  # (forgatókönyv, címke, szín, vonalstílus, jelölő)
    ("S1", "saját GLOSA, v_min 5", OWN, "--", "o"),
    ("S1_vmin3", "saját GLOSA, v_min 3", OWN, "-", "s"),
    ("S4", "beépített device.glosa, v_min 5", BUILTIN, "--", "o"),
    ("S4_vmin3", "beépített device.glosa, v_min 3", BUILTIN, "-", "s"),
]


def fig_penetration(summary: pd.DataFrame) -> Path:
    base = summary[summary.scenario == "S0"].iloc[0]
    metrics = [
        ("stops_per_vehicle", "Megállás / jármű"),
        ("waiting_time_s", "Várakozási idő (s / jármű)"),
        ("co2_g_per_km", "CO₂ (g/km)"),
    ]
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.6))
    for ax, (metric, title) in zip(axes, metrics, strict=True):
        for scenario, label, color, ls, marker in SERIES:
            rows = summary[summary.scenario == scenario].sort_values("penetration")
            x = [0.0] + list(rows.penetration * 100)
            y = [base[metric + "_mean"]] + list(rows[metric + "_mean"])
            s = [base[metric + "_std"]] + list(rows[metric + "_std"].fillna(0))
            ax.fill_between(
                x,
                [a - b for a, b in zip(y, s, strict=True)],
                [a + b for a, b in zip(y, s, strict=True)],
                color=color,
                alpha=0.12,
                linewidth=0,
            )
            ax.plot(x, y, color=color, linestyle=ls, marker=marker, markersize=MARKER, linewidth=LINE_W, label=label)
        ax.set_title(title)
        ax.set_xlabel("V2X-penetráció (%)")
        ax.set_xticks([0, 25, 50, 75, 100])
    handles, labels = axes[0].get_legend_handles_labels()
    fig.suptitle("A penetráció hatása (5 seed átlaga, a sáv ± szórás; 0% = alapeset)",
                 x=0.01, ha="left", y=0.995, fontsize=12, fontweight="bold")  # fmt: skip
    fig.legend(handles, labels, loc="upper left", bbox_to_anchor=(0.01, 0.93), ncol=4)
    fig.text(0.99, 0.01, "A CO₂-tengely nem nulláról indul.", ha="right", color=MUTED, fontsize=8)
    fig.subplots_adjust(top=0.76, bottom=0.14, wspace=0.25)
    return save(fig, "fig_penetracio.png")


# --- 3. Sebességprofil egy járműre -------------------------------------------------------------------
def pick_vehicle(base_run: Path, glosa_run: Path) -> str:
    """Az a keleti irányú jármű, amelynél a GLOSA a legtöbb megállást spórolta meg (a flow-k azonosak)."""

    def stops(run: Path) -> dict[str, int]:
        return {
            t.get("id"): int(t.get("waitingCount"))
            for t in ET.parse(run / "tripinfo.xml").getroot().iter("tripinfo")
            if t.get("id", "").startswith("corridor_EB") and 300 <= float(t.get("depart")) <= 1500
        }

    a, b = stops(base_run), stops(glosa_run)
    return max((v for v in a if v in b), key=lambda v: (a[v] - b[v], -b[v]))


def fig_speed_profile(corridor: Corridor) -> Path:
    (_, run_a), (_, run_b) = TS_RUNS.items()
    veh = pick_vehicle(run_a, run_b)
    fig, ax = plt.subplots(figsize=(11, 4.4))
    for (label, run), color in zip(TS_RUNS.items(), (MUTED, OWN), strict=True):
        pts = trajectories(run / "fcd.xml", corridor, veh)[veh]
        ax.plot([p for _, p, _ in pts], [v * MS_TO_KMH for _, _, v in pts], color=color, linewidth=LINE_W, label=label)
    for i, (pos, _, _) in enumerate(corridor.stop_lines, start=1):
        ax.axvline(pos, color=AXIS, linewidth=1, linestyle=":", zorder=1)
        ax.text(pos, ax.get_ylim()[1], f"L{i}", ha="center", va="bottom", color=MUTED, fontsize=9)
    ax.set_xlabel(f"Pozíció a Füredi úton, kelet felé (m) · L1–L{len(corridor.stop_lines)}: az út lámpás csomópontjai")
    ax.set_ylabel("Sebesség (km/h)")
    ax.set_ylim(bottom=0)
    ax.legend(loc="lower right")
    ax.set_title(f"Sebességprofil: {veh}, ugyanaz a jármű GLOSA nélkül és GLOSA-val", pad=18)
    return save(fig, "fig_sebessegprofil.png")


# --- 4. Hatótáv és zavart kommunikáció ---------------------------------------------------------------
def fig_range_and_comm(summary: pd.DataFrame) -> Path:
    base = summary[summary.scenario == "S0"].iloc[0]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.4))

    s2 = summary[summary.scenario == "S2"].sort_values("range_m")
    labels = [f"{r:.0f} m" for r in s2.range_m]
    ax1.bar(labels, s2.stops_per_vehicle_mean, yerr=s2.stops_per_vehicle_std, color=OWN, width=0.55,
            capsize=4, ecolor=INK_2, edgecolor=SURFACE, linewidth=2)  # fmt: skip
    ax1.axhline(base.stops_per_vehicle_mean, color=MUTED, linestyle="--", linewidth=1.2)
    ax1.text(
        len(labels) - 0.5, base.stops_per_vehicle_mean, "  alapeset (0% V2X)", va="bottom", ha="right", color=MUTED
    )
    ax1.set_title("Hatótáv (50% penetráció, v_min 5): megállás / jármű")
    ax1.set_ylim(0, base.stops_per_vehicle_mean * 1.15)
    for i, v in enumerate(s2.stops_per_vehicle_mean):
        ax1.text(i, v / 2, f"{v:.2f}", ha="center", color="#ffffff", fontweight="bold")

    s3 = summary[summary.scenario == "S3"].sort_values(["packet_loss", "delay_steps"])
    names = {(0.0, 0): "zavartalan", (0.2, 0): "20% vesztés", (0.0, 2): "2 s késés", (0.2, 2): "mindkettő"}
    labels3 = [names[(round(r.packet_loss, 2), int(r.delay_steps))] for r in s3.itertuples()]
    # pontdiagram, nem oszlop: a néhány g/km-es különbség csak nem nulláról induló tengelyen látszik,
    # egy levágott oszlop viszont eltúlozná az arányokat
    x3 = range(len(labels3))
    ax2.errorbar(x3, s3.co2_g_per_km_mean, yerr=s3.co2_g_per_km_std, fmt="o", color=OWN, markersize=9,
                 capsize=4, ecolor=INK_2, linewidth=LINE_W)  # fmt: skip
    ax2.set_xticks(list(x3), labels3)
    ax2.set_xlim(-0.5, len(labels3) - 0.5)
    ax2.axhline(base.co2_g_per_km_mean, color=MUTED, linestyle="--", linewidth=1.2)
    ax2.text(len(labels3) - 0.55, base.co2_g_per_km_mean, "alapeset (0% V2X)", va="bottom", ha="right", color=MUTED)
    for i, v in zip(x3, s3.co2_g_per_km_mean, strict=True):
        ax2.text(i + 0.12, v, f"{v:.1f}", va="center", color=INK_2)
    ax2.set_title("Zavart kommunikáció (100%, v_min 5): CO₂ (g/km)")
    ax2.text(0, -0.2, "A függőleges tengely nem nulláról indul.", transform=ax2.transAxes, color=MUTED, fontsize=8)
    fig.tight_layout()
    return save(fig, "fig_hatotav_kommunikacio.png")


# --- 5. Felszerelt vs. felszerelés nélküli járművek ----------------------------------------------------
def equipped_split(scenario: str) -> pd.DataFrame:
    rows = []
    for tripinfo in sorted((OUTPUT / scenario).glob("*/s*/tripinfo.xml")):
        params = yaml.safe_load((tripinfo.parent / "params.yaml").read_text(encoding="utf-8"))
        pen = float(params["v2x"]["penetration"])
        for t in ET.parse(tripinfo).getroot().iter("tripinfo"):
            if t.get("id", "").startswith("corridor_"):
                rows.append(
                    {
                        "penetration": pen,
                        "v2x": t.get("vType") == "car_v2x",  # a felszerelt jármű típusa futás közben car_v2x lett
                        "stops": int(t.get("waitingCount")),
                        "seed": tripinfo.parent.name,
                    }
                )
    df = pd.DataFrame(rows)
    per_seed = df.groupby(["penetration", "v2x", "seed"]).stops.mean().reset_index()
    return per_seed.groupby(["penetration", "v2x"]).stops.agg(["mean", "std"]).reset_index()


def fig_equipped(summary: pd.DataFrame) -> Path:
    base = summary[summary.scenario == "S0"].iloc[0]
    split = equipped_split("S1_vmin3")
    fig, ax = plt.subplots(figsize=(8.5, 4.6))
    for is_v2x, label, color, marker in (
        (True, "V2X-es (GLOSA-t kap)", OWN, "o"),
        (False, "felszerelés nélküli", PLAIN, "s"),
    ):
        rows = split[split.v2x == is_v2x].sort_values("penetration")
        x, y, s = list(rows.penetration * 100), list(rows["mean"]), list(rows["std"].fillna(0))
        if not is_v2x:
            x, y, s = [0.0] + x, [base.stops_per_vehicle_mean] + y, [base.stops_per_vehicle_std] + s
        ax.errorbar(
            x, y, yerr=s, color=color, marker=marker, markersize=MARKER, linewidth=LINE_W, capsize=3, label=label
        )
        ax.text(x[-1] + 2, y[-1], label, color=INK_2, va="center", fontsize=9)  # közvetlen címke (a türkiz 3:1 alatt)
    ax.set_xlim(-3, 125)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_ylim(bottom=0)
    ax.set_xlabel("V2X-penetráció (%)")
    ax.set_ylabel("Megállás / jármű (a folyosón)")
    ax.legend(loc="lower left")
    ax.set_title("Profitálnak-e a sima autók? (saját GLOSA, v_min 3, 5 seed)")
    return save(fig, "fig_felszerelt.png")


QUEUE_SERIES = [  # (forgatókönyv, címke, szín, jelölő) — mind v_min 3
    ("S1_vmin3", "saját GLOSA", OWN, "o"),
    ("S6_vmin3", "saját GLOSA, sorhossz-tudatos", PLAIN, "s"),
    ("S4_vmin3", "beépített device.glosa", BUILTIN, "D"),
]


def fig_queue(summary: pd.DataFrame) -> Path:
    """M7: a sorhossz-tudatos változat a sima saját és a beépített GLOSA mellett (v_min 3)."""
    base = summary[summary.scenario == "S0"].iloc[0]
    # Az időveszteség (timeLoss) itt szándékosan nem szerepel: a beépített eszköz menet közben emeli a
    # sebességszorzót, ezzel a SUMO viszonyítási alapját is, így a két rendszer között nem összevethető.
    metrics = [("stops_per_vehicle", "Megállás / jármű"), ("waiting_time_s", "Várakozási idő (s / jármű)"),
               ("co2_g_per_km", "CO₂ (g/km)")]  # fmt: skip
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.6))
    for ax, (metric, title) in zip(axes, metrics, strict=True):
        for scenario, label, color, marker in QUEUE_SERIES:
            rows = summary[summary.scenario == scenario].sort_values("penetration")
            x = [0.0] + list(rows.penetration * 100)
            y = [base[metric + "_mean"]] + list(rows[metric + "_mean"])
            s = [base[metric + "_std"]] + list(rows[metric + "_std"].fillna(0))
            ax.errorbar(
                x, y, yerr=s, color=color, marker=marker, markersize=MARKER, linewidth=LINE_W, capsize=3, label=label
            )
        ax.set_title(title)
        ax.set_xlabel("V2X-penetráció (%)")
        ax.set_xticks([0, 25, 50, 75, 100])
    handles, labels = axes[0].get_legend_handles_labels()
    fig.suptitle("M7: sorhossz-tudatos GLOSA (v_min 3 m/s, 5 seed, ± szórás)",
                 x=0.01, ha="left", y=0.995, fontsize=12, fontweight="bold")  # fmt: skip
    fig.legend(handles, labels, loc="upper left", bbox_to_anchor=(0.01, 0.93), ncol=3)
    fig.subplots_adjust(top=0.76, bottom=0.14, wspace=0.25)
    return save(fig, "fig_sorhossz.png")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.parse_args()
    style()
    summary = pd.read_csv(SUMMARY)
    corridor = corridor_eastbound(NET, CORRIDOR_ROUTES)
    programs = tls_programs(NET)
    print(f"Folyosó (kelet felé): {corridor.length:.0f} m, {len(corridor.stop_lines)} lámpa")
    fig_space_time(corridor, programs)
    fig_penetration(summary)
    fig_speed_profile(corridor)
    fig_range_and_comm(summary)
    fig_equipped(summary)
    if (summary.scenario == "S6_vmin3").any():
        fig_queue(summary)


if __name__ == "__main__":
    main()
