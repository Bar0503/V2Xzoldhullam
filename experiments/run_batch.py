"""A teljes kísérleti mátrix futtatása párhuzamosan, libsumo-val (fej nélkül).

Futtatás (WSL terminál, aktivált venv, a repó gyökeréből):
    python experiments/run_batch.py                    # minden forgatókönyv, a kész futásokat kihagyja
    python experiments/run_batch.py --only S1 S4 --workers 8
    python experiments/run_batch.py --force            # mindent újrafuttat
Utána: python analysis/aggregate.py
"""

from __future__ import annotations

import os

os.environ.setdefault("V2X_LIBSUMO", "1")  # a v2x_glosa importja ELŐTT kell beállítani (lásd v2x_glosa/sim.py)

import argparse  # noqa: E402
import dataclasses  # noqa: E402
import itertools  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from collections.abc import Callable  # noqa: E402
from concurrent.futures import ProcessPoolExecutor, as_completed  # noqa: E402
from dataclasses import dataclass, field  # noqa: E402
from pathlib import Path  # noqa: E402
from typing import Any  # noqa: E402

import yaml  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from v2x_glosa.config import DEFAULT_CONFIG, Config, load_config, validate_config  # noqa: E402
from v2x_glosa.runner import run, run_dir  # noqa: E402

EXPERIMENTS = Path("config") / "experiments.yaml"
QUIET_SUMO = ["--no-warnings", "--duration-log.statistics", "false"]
MAX_DEFAULT_WORKERS = 8

Setter = Callable[[Config, Any], Config]
replace = dataclasses.replace

# kísérleti paraméter -> (hogyan írja át a konfigot, címke a mappanévben)
PARAMETERS: dict[str, tuple[Setter, str | None]] = {
    "penetration": (lambda c, v: replace(c, v2x=replace(c.v2x, penetration=float(v))), "p{:.2f}"),
    "range_m": (lambda c, v: replace(c, v2x=replace(c.v2x, range_m=float(v))), "r{:.0f}"),
    "v_min": (lambda c, v: replace(c, glosa=replace(c.glosa, min_speed=float(v))), "vmin{:g}"),
    "packet_loss": (lambda c, v: replace(c, v2x=replace(c.v2x, packet_loss=float(v))), "loss{:.2f}"),
    "delay_steps": (lambda c, v: replace(c, v2x=replace(c.v2x, delay_steps=int(v))), "d{:d}"),
    "builtin": (lambda c, v: replace(c, glosa=replace(c.glosa, builtin=bool(v))), None),
    "use_queue": (lambda c, v: replace(c, glosa=replace(c.glosa, use_queue=bool(v))), None),
}


@dataclass(frozen=True)
class Job:
    scenario: str
    variant: str
    params: dict[str, Any] = field(hash=False)
    seed: int
    fcd: bool


def variant_label(params: dict[str, Any]) -> str:
    parts = [label.format(params[k]) for k, (_, label) in PARAMETERS.items() if k in params and label]
    return "_".join(parts) or "base"


def wants_fcd(fcd_runs: list[dict[str, Any]], scenario: str, params: dict[str, Any], seed: int) -> bool:
    return any(
        rule.get("scenario") == scenario
        and rule.get("seed") == seed
        and all(params.get(k) == v for k, v in rule.items() if k not in ("scenario", "seed"))
        for rule in fcd_runs
    )


def expand(experiments: dict[str, Any], only: list[str] | None) -> list[Job]:
    """A mátrix kibontása: forgatókönyvenként a listás paraméterek Descartes-szorzata × seed-ek."""
    jobs: list[Job] = []
    for scenario, grid in experiments["scenarios"].items():
        if only and scenario not in only:
            continue
        unknown = set(grid) - PARAMETERS.keys()
        if unknown:
            raise SystemExit(f"Ismeretlen paraméter a(z) {scenario} forgatókönyvben: {sorted(unknown)}")
        keys = list(grid)
        for values in itertools.product(*(grid[k] for k in keys)):
            params = dict(zip(keys, values, strict=True))
            for seed in experiments["seeds"]:
                fcd = wants_fcd(experiments.get("fcd_runs", []), scenario, params, seed)
                jobs.append(Job(scenario, variant_label(params), params, seed, fcd))
    return jobs


def configure(base: Config, job: Job) -> Config:
    cfg = replace(base, simulation=replace(base.simulation, seed=job.seed))
    for key, value in job.params.items():
        cfg = PARAMETERS[key][0](cfg, value)
    return validate_config(cfg)


def run_job(job: Job, config_path: Path) -> tuple[Job, float]:
    """Egy futás egy külön folyamatban (a libsumo folyamatonként egy szimulációt kezel)."""
    started = time.perf_counter()
    cfg = configure(load_config(config_path), job)
    run(cfg, gui=False, extra_args=QUIET_SUMO, record=job.scenario, variant=job.variant, fcd=job.fcd, verbose=False)
    return job, time.perf_counter() - started


def main() -> None:
    parser = argparse.ArgumentParser(description="Kísérleti mátrix futtatása")
    parser.add_argument("--experiments", type=Path, default=EXPERIMENTS)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--only", nargs="+", help="csak ezek a forgatókönyvek")
    parser.add_argument("--workers", type=int, default=min(MAX_DEFAULT_WORKERS, os.cpu_count() or 1))
    parser.add_argument("--force", action="store_true", help="a már kész futásokat is újrafuttatja")
    args = parser.parse_args()

    experiments = yaml.safe_load(args.experiments.read_text(encoding="utf-8"))
    base = load_config(args.config)
    jobs = expand(experiments, args.only)
    todo = [
        j
        for j in jobs
        if args.force or not (run_dir(configure(base, j), j.scenario, j.variant) / "metrics.json").exists()
    ]
    print(f"{len(jobs)} futás a mátrixban, ebből {len(todo)} fut most ({args.workers} párhuzamos folyamat)")

    started = time.perf_counter()
    # max_tasks_per_child=1: minden futás friss folyamatban, a libsumo állapota nem öröklődik
    with ProcessPoolExecutor(max_workers=args.workers, max_tasks_per_child=1) as pool:
        futures = [pool.submit(run_job, job, args.config) for job in todo]
        for done, future in enumerate(as_completed(futures), start=1):
            job, seconds = future.result()
            print(f"[{done}/{len(todo)}] {job.scenario}/{job.variant}/s{job.seed} kész ({seconds:.0f} s)")
    print(f"Összesen {time.perf_counter() - started:.0f} s")


if __name__ == "__main__":
    main()
