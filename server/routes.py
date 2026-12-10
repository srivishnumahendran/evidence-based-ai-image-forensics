"""HTTP routes: the JSON API under /api and the compiled React frontend."""

import logging

import torch
from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from starlette.concurrency import run_in_threadpool

from server import config, guards, inference, readiness

LOGGER = logging.getLogger("tracelens")
api = APIRouter(prefix="/api")
frontend = APIRouter(include_in_schema=False)


@api.get("/health")
def health():
    """Liveness plus the capabilities the frontend displays (no secrets, no host details)."""
    return {
        "status": "ok",
        "app": config.APP_NAME,
        "version": config.APP_VERSION,
        "frontend_built": (config.DIST / "index.html").is_file(),
        "device": inference.device_name(),
        "cuda_available": torch.cuda.is_available(),
        "vlm_enabled": config.VLM_ENABLED,
        "cv_loaded": inference.cv_loaded(),
        "qwen_loaded": inference.vlm_loaded(),
        "readiness": readiness.STATE["state"],
        "limits": {
            "max_upload_mb": config.MAX_UPLOAD_BYTES // (1024 * 1024),
            "max_image_megapixels": config.MAX_IMAGE_PIXELS // 1_000_000,
            "max_pending_analyses": config.MAX_PENDING_ANALYSES,
            "rate_limit_per_minute": config.RATE_LIMIT_PER_MINUTE,
        },
    }


@api.get("/ready")
def ready():
    body = {
        "ready": readiness.is_ready(),
        "state": readiness.STATE["state"],
        "detail": readiness.STATE["detail"],
        "warmup_seconds": readiness.STATE["warmup_seconds"],
        "cv_loaded": inference.cv_loaded(),
    }
    return JSONResponse(body, status_code=200 if body["ready"] else 503)


@api.post("/analyze")
async def analyze(request: Request, file: UploadFile = File(...), include_vlm: bool = Form(False)):
    guards.check_rate_limit(request.client.host if request.client else "unknown")
    with guards.in_flight:
        try:
            if file.content_type not in config.SUPPORTED_TYPES:
                raise HTTPException(status_code=415, detail="Upload a PNG, JPEG or WebP image")
            data = await file.read(config.MAX_UPLOAD_BYTES + 1)
            await file.close()
            if len(data) > config.MAX_UPLOAD_BYTES:
                raise HTTPException(status_code=413, detail="Image exceeds the 20 MB limit")
            if not data:
                raise HTTPException(status_code=400, detail="The uploaded image is empty")
            # Decode off the event loop so a 20 MP upload cannot stall /api/ready or other requests.
            image = await run_in_threadpool(inference.prepare_image, data)
            del data
            result = await run_in_threadpool(inference.analyze_sync, image, include_vlm)
            readiness.mark_ready()
            return result
        except HTTPException:
            raise
        except Exception as exc:
            LOGGER.exception("Analysis failed")  # the stack trace stays in the server log
            raise HTTPException(
                status_code=500,
                detail=f"CV inference failed: {type(exc).__name__}. Check the server log.",
            ) from exc


def _dist_file(name, media_type=None):
    path = config.DIST / name
    if not path.is_file():
        raise HTTPException(status_code=404, detail=f"{name} not built")
    return FileResponse(path, media_type=media_type)


@frontend.get("/favicon.svg")
def favicon():
    return _dist_file("favicon.svg", "image/svg+xml")


@frontend.api_route("/", methods=["GET", "HEAD"])
def index():
    path = config.DIST / "index.html"
    if not path.is_file():
        raise HTTPException(status_code=503, detail="React build missing: run npm --prefix frontend run build")
    return FileResponse(path)
