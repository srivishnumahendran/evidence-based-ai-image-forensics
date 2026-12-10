"""Runtime settings, read once from environment variables at import time."""

import os
from pathlib import Path

# Never reach the network for model files; the optional VLM must already be cached.
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
os.environ.setdefault("HF_ENABLE_PARALLEL_LOADING", "true")
os.environ.setdefault("HF_PARALLEL_LOADING_WORKERS", "2")


def _int_env(name, default, minimum):
    return max(minimum, int(os.environ.get(name, str(default))))


ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "frontend" / "dist"
CHECKPOINTS = ROOT / "checkpoints"
DETECTOR_CHECKPOINT = CHECKPOINTS / "deit_tiny_detector.pt"
REGION_CHECKPOINT = CHECKPOINTS / "deit_region_calibrated.pt"

APP_NAME = "TraceLens"
APP_VERSION = "1.1.0"

# Upload limits (the Caddy proxy additionally rejects bodies over 25 MB).
MAX_UPLOAD_BYTES = 20 * 1024 * 1024
MAX_IMAGE_PIXELS = 20_000_000
MAX_DIMENSION = 2048
SUPPORTED_TYPES = frozenset({"image/jpeg", "image/png", "image/webp"})

# The optional Qwen2.5-VL observer needs a CUDA GPU; off unless explicitly enabled.
VLM_ENABLED = os.environ.get("TRACELENS_ENABLE_VLM", "0") == "1"
# Load the models and run one inference at startup so the first visitor gets a warm server.
WARMUP_ON_START = os.environ.get("TRACELENS_WARMUP", "0") == "1"
# Analyses running + queued for the model lock; more get 429 at once, bounding memory.
MAX_PENDING_ANALYSES = _int_env("TRACELENS_MAX_PENDING_ANALYSES", 2, 1)
# Per-client analyses per minute (0 = off). Behind Caddy the client is the X-Forwarded-For
# address, which uvicorn trusts only from FORWARDED_ALLOW_IPS.
RATE_LIMIT_PER_MINUTE = _int_env("TRACELENS_RATE_LIMIT_PER_MINUTE", 0, 0)
