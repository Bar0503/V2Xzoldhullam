"""Futások összevetése: metrics.json-ok → Markdown-táblázat, az első futáshoz viszonyított változással.

Futtatás (a repó gyökeréből):
    python analysis/compare.py output/S0/p0.00/s42 output/S1/p1.00/s42
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

# (kulcs, fejléc, formátum)
COLUMNS: list[tuple[str, str, str]] = [
    ("stops_per_vehicle", "Megállás / jármű", "{:.2f}"),
    ("waiting_time_s", "Várakozás (s)", "{:.1f}"),
    ("travel_time_s", "Menetidő (s)", "{:.1f}"),
    ("time_loss_s", "Időveszteség (s)", "{:.1f}"),
    ("co2_g_per_km", "CO₂ (g/km)", "{:.0f}"),
    ("fuel_l_per_100km", "Üzemanyag (l/100 km)", "{:.2f}"),
    ("accel_std_ms2", "Gyorsulás szórása (m/s²)", "{:.3f}"),
    ("green_arrival_rate", "Zöldre érkezés", "{:.0%}"),
]


def load(run: Path) -> dict[str, float]:
    return json.loads((run / "metrics.json").read_text(encoding="utf-8"))


def relative_change(value: float, base: float) -> str:
    return "" if base == 0 else f" ({(value - base) / base:+.0%})"


def table(runs: list[Path]) -> str:
    rows = [load(r) for r in runs]
    base = rows[0]
    header = "| Futás | " + " | ".join(title for _, title, _ in COLUMNS) + " |"
    sep = "| --- " * (len(COLUMNS) + 1) + "|"
    lines = [header, sep]
    for run, row in zip(runs, rows, strict=True):
        cells = []
        for key, _, fmt in COLUMNS:
            cell = fmt.format(row[key])
            if row is not base:
                cell += relative_change(row[key], base[key])
            cells.append(cell)
        label = "/".join(run.parts[-3:])
        lines.append(f"| {label} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("runs", nargs="+", type=Path, help="futásmappák; az első a viszonyítási alap")
    print(table(parser.parse_args().runs))


if __name__ == "__main__":
    main()
