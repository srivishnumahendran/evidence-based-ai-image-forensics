"""Liveness vs readiness.

/api/health (liveness) only means the process answers HTTP. /api/ready (readiness) means
both checkpoints are loaded AND a complete inference has succeeded, either the start-up
warm-up or a real request.
"""

import logging
import threading
import time

from PIL import Image

LOGGER = logging.getLogger("tracelens")

STATE = {"state": "not_started", "detail": None, "warmup_seconds": None}


def mark_ready():
    if STATE["state"] != "ready":
        STATE.update(state="ready", detail=None)


def is_ready():
    return STATE["state"] == "ready"


def warm_up():
    from server.inference import analyze_sync

    STATE.update(state="warming_up", detail=None)
    start = time.perf_counter()
    try:
        analyze_sync(Image.new("RGB", (256, 256), (128, 128, 128)), False)
    except Exception as exc:  # keep serving; /api/ready reports the failure
        LOGGER.exception("Model warm-up failed")
        STATE.update(state="failed", detail=f"Warm-up failed: {type(exc).__name__}")
        return
    STATE["warmup_seconds"] = round(time.perf_counter() - start, 3)
    mark_ready()
    LOGGER.warning("TraceLens models ready (warm-up %.1fs)", STATE["warmup_seconds"])


def start_warm_up_thread():
    threading.Thread(target=warm_up, name="tracelens-warmup", daemon=True).start()
