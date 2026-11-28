"""A szimulátor-kötés kiválasztása: TraCI (alapértelmezett, kell a GUI-hoz) vagy libsumo (gyors, fej nélküli).

A libsumo ugyanazt az API-t adja, de a SUMO-t a Python-folyamaton belül futtatja, socket nélkül,
így a kötegelt mérés többszörösen gyorsabb. Választás a V2X_LIBSUMO=1 környezeti változóval,
még a v2x_glosa modulok importálása előtt (az experiments/run_batch.py ezt állítja be).
"""

from __future__ import annotations

import os

USE_LIBSUMO = os.environ.get("V2X_LIBSUMO") == "1"

if USE_LIBSUMO:
    import libsumo as traci  # noqa: F401
else:
    import traci  # noqa: F401
