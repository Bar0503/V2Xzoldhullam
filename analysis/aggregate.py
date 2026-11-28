"""A futások összesítése: output/<forgatókönyv>/<változat>/s<seed>/metrics.json → results/summary.csv.

Változatonként (forgatókönyv + paraméterek) a seed-ek átlaga és szórása minden mérőszámra.
Futtatás (a repó gyökeréből):  python analysis/aggregate.py
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd
import yaml

OUTPUT_ROOT = Path("output")
SUMMARY_CSV = Path("results") / "summary.csv"
METRICS = [
    "stops_per_vehicle",
    "waiting_time_s",
    "travel_time_s",
    "time_loss_s",
    "co2_g_per_km",
    "fuel_l_per_100km",
    "accel_std_ms2",
    "green_arrival_rate",
]
SCENARIO_ORDER = ["S0", "S1", "S1_vmin3", "S2", "S3", "S4", "S4_vmin3", "S6", "S6_vmin3"]


def collect(root: Path) -> pd.DataFrame:
    """Egy sor = egy futás: a paraméterek (a params.yaml-ból) és a mérőszámok."""
    rows = []
    for metrics_file in sorted(root.glob("*/*/s*/metrics.json")):
        run = metrics_file.parent
        params = yaml.safe_load((run / "params.yaml").read_text(encoding="utf-8"))
        rows.append(
            {
                "scenario": run.parts[-3],
                "variant": run.parts[-2],
                "seed": params["simulation"]["seed"],
                "penetration": params["v2x"]["penetration"],
                "range_m": params["v2x"]["range_m"],
                "packet_loss": params["v2x"]["packet_loss"],
                "delay_steps": params["v2x"]["delay_steps"],
                "v_min": params["glosa"]["min_speed"],
                "builtin": params["glosa"]["builtin"],
                "use_queue": params["glosa"].get("use_queue", False),
                **json.loads(metrics_file.read_text(encoding="utf-8")),
            }
        )
    if not rows:
        raise SystemExit(f"Nincs metrics.json a(z) {root} alatt")
    return pd.DataFrame(rows)


def summarize(runs: pd.DataFrame) -> pd.DataFrame:
    keys = [
        "scenario",
        "variant",
        "penetration",
        "range_m",
        "packet_loss",
        "delay_steps",
        "v_min",
        "builtin",
        "use_queue",
    ]
    grouped = runs.groupby(keys, dropna=False)
    summary = grouped[METRICS].agg(["mean", "std"])
    summary.columns = [f"{metric}_{stat}" for metric, stat in summary.columns]
    summary.insert(0, "seeds", grouped.size())
    summary = summary.reset_index()
    order = {name: i for i, name in enumerate(SCENARIO_ORDER)}
    summary["_order"] = summary["scenario"].map(lambda s: order.get(s, len(order)))
    return summary.sort_values(["_order", "variant"]).drop(columns="_order")


def markdown(summary: pd.DataFrame) -> str:
    """Rövid táblázat a legfontosabb mérőszámokkal: átlag ± szórás."""

    def cell(row: pd.Series, metric: str, fmt: str) -> str:
        return f"{fmt.format(row[metric + '_mean'])} ± {fmt.format(row[metric + '_std'])}"

    lines = [
        "| Forgatókönyv | Változat | Megállás / jármű | Várakozás (s) | Menetidő (s) | CO₂ (g/km) | Zöldre érkezés |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for _, row in summary.iterrows():
        lines.append(
            f"| {row['scenario']} | {row['variant']} | {cell(row, 'stops_per_vehicle', '{:.2f}')} | "
            f"{cell(row, 'waiting_time_s', '{:.1f}')} | {cell(row, 'travel_time_s', '{:.1f}')} | "
            f"{cell(row, 'co2_g_per_km', '{:.1f}')} | {cell(row, 'green_arrival_rate', '{:.2f}')} |"
        )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=OUTPUT_ROOT)
    parser.add_argument("--out", type=Path, default=SUMMARY_CSV)
    args = parser.parse_args()
    summary = summarize(collect(args.root))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    summary.to_csv(args.out, index=False, float_format="%.4f")
    print(markdown(summary))
    print(f"\nMentve: {args.out}")


if __name__ == "__main__":
    main()
