"""Demó-GIF a SUMO-GUI-ból: egy követett GLOSA-jármű útja a Füredi úton, RSU-körökkel és vonalakkal.

Futtatás (WSL terminál, aktivált venv, a repó gyökeréből; TraCI kell, libsumo nem):
    python experiments/record_demo.py                       # → docs/media/demo.gif
    python experiments/record_demo.py --track corridor_EB.30 --seconds 240
A képkockákat a sumo-gui menti (traci.gui.screenshot), az összefűzés Pillow-val történik (ffmpeg nem kell).
"""

from __future__ import annotations

import argparse
import dataclasses
import shutil
import sys
import tempfile
from pathlib import Path

from PIL import Image

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from v2x_glosa.config import DEFAULT_CONFIG, load_config  # noqa: E402
from v2x_glosa.runner import run  # noqa: E402
from v2x_glosa.sim import traci  # noqa: E402

OUTPUT_GIF = Path("docs") / "media" / "demo.gif"
WINDOW_SIZE = "1280,760"
GIF_WIDTH = 640  # px; a README-ben ennél szélesebb úgysem jelenik meg
GIF_COLORS = 128  # palettaméret: kisebb fájl, a GUI kevés színt használ
FRAME_MS = 80  # egy képkocka ideje a GIF-ben


def build_gif(frames: list[Path], out: Path) -> None:
    images = []
    for path in frames:
        with Image.open(path) as img:
            img = img.convert("RGB")
            height = round(img.height * GIF_WIDTH / img.width)
            images.append(img.resize((GIF_WIDTH, height), Image.LANCZOS).quantize(colors=GIF_COLORS))
    out.parent.mkdir(parents=True, exist_ok=True)
    images[0].save(out, save_all=True, append_images=images[1:], duration=FRAME_MS, loop=0, optimize=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--track", default="corridor_EB.20", help="a követett jármű (a folyosó-flow-ból)")
    parser.add_argument(
        "--seconds", type=float, default=260.0, help="ennyi szimulációs másodpercet rögzít az induláskor"
    )
    parser.add_argument("--every", type=int, default=2, help="minden n-edik lépésből lesz képkocka")
    parser.add_argument("--zoom", type=float, default=2200.0, help="a követő kamera nagyítása (%%)")
    parser.add_argument("--out", type=Path, default=OUTPUT_GIF)
    args = parser.parse_args()

    cfg = load_config(args.config)
    cfg = dataclasses.replace(
        cfg,
        v2x=dataclasses.replace(cfg.v2x, penetration=1.0),
        glosa=dataclasses.replace(cfg.glosa, min_speed=3.0),
        simulation=dataclasses.replace(cfg.simulation, gui_delay_ms=0),
    )
    frame_dir = Path(tempfile.mkdtemp(prefix="v2x_demo_"))
    frames: list[Path] = []
    state = {"start": None, "step": 0}

    def on_step(now: float) -> None:
        if state["start"] is None:
            if args.track in traci.vehicle.getIDList():
                state["start"] = now
                traci.gui.trackVehicle(traci.gui.DEFAULT_VIEW, args.track)
                traci.gui.setZoom(traci.gui.DEFAULT_VIEW, args.zoom)
            return
        if now - state["start"] > args.seconds:
            return
        state["step"] += 1
        if state["step"] % args.every == 0:
            path = frame_dir / f"frame_{len(frames):04d}.png"
            traci.gui.screenshot(traci.gui.DEFAULT_VIEW, str(path))
            frames.append(path)

    end = cfg.simulation.end_s
    try:
        run(cfg, gui=True, extra_args=["--window-size", WINDOW_SIZE, "--no-warnings"], verbose=False,
            on_step=on_step)  # fmt: skip
        written = [p for p in frames if p.exists()]  # az utolsó kép mentése a GUI-ban késhet
        if not written:
            raise SystemExit(f"Nem készült képkocka (indult-e {args.track} {end} s előtt?)")
        build_gif(written, args.out)
        print(f"{len(written)} képkocka → {args.out} ({args.out.stat().st_size / 1e6:.1f} MB)")
    finally:
        shutil.rmtree(frame_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
