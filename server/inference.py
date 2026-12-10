"""Model loading, image decoding and the synchronous analysis call.

The CV models (Stage 1 detector + Stage 2 region model) load lazily on first use. The
optional Qwen VLM and its packages are imported only if TRACELENS_ENABLE_VLM=1 and a request
asks for it, so a CPU deployment never needs transformers, bitsandbytes or qwen-vl-utils.
"""

import io
import threading
import time
from functools import lru_cache
from pathlib import Path

import torch
from fastapi import HTTPException
from PIL import Image, ImageOps, UnidentifiedImageError

from server import config, presentation
from src.inference.evidence_quality import summarize_evidence
from src.inference.pipeline import ForensicsPipeline
from src.vlm.grounded_pipeline import analyze_image
from src.vlm.report_builder import build_forensic_report

# Serialises model access and prevents two lazy initialisations at once.
_MODEL_LOCK = threading.Lock()

VLM_DISABLED_MESSAGE = (
    "Experimental VLM is disabled on this server (CPU deployment). The independent CV results are unaffected."
)


def device_name():
    return "cuda" if torch.cuda.is_available() else "cpu"


@lru_cache(maxsize=1)
def get_cv_pipeline():
    return ForensicsPipeline(
        checkpoint_path=str(config.REGION_CHECKPOINT),
        detector_checkpoint_path=str(config.DETECTOR_CHECKPOINT),
        device=device_name(),
    )


@lru_cache(maxsize=1)
def get_visual_observer():
    if not torch.cuda.is_available():
        raise RuntimeError("A CUDA GPU is required for this 4-bit Qwen setup")
    # Imported lazily: only GPU deployments with the VLM enabled install these packages.
    from src.vlm.qwen_explainer import QwenEvidenceExplainer
    from src.vlm.structured_observer import StructuredQwenObserver

    snapshot_dir = Path.home() / ".cache/huggingface/hub/models--Qwen--Qwen2.5-VL-3B-Instruct/snapshots"
    candidates = sorted(
        candidate.parent
        for candidate in snapshot_dir.glob("*/config.json")
        if len(list(candidate.parent.glob("*.safetensors"))) == 2
    )
    if not candidates:
        raise FileNotFoundError("The locally cached Qwen model was not found")
    return StructuredQwenObserver(QwenEvidenceExplainer(model_name=str(candidates[-1]), load_in_4bit=True))


def cv_loaded():
    return get_cv_pipeline.cache_info().currsize > 0


def vlm_loaded():
    return get_visual_observer.cache_info().currsize > 0


def prepare_image(data):
    """Decode, bound and orient an upload. Raises HTTPException 400/413 for bad input."""
    try:
        with Image.open(io.BytesIO(data)) as opened:
            width, height = opened.size
            if width < 1 or height < 1 or width * height > config.MAX_IMAGE_PIXELS:
                raise HTTPException(status_code=413, detail="Image has too many pixels (20 million maximum)")
            opened.load()
            image = ImageOps.exif_transpose(opened).convert("RGB")
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as exc:
        raise HTTPException(status_code=400, detail="Cannot decode the uploaded image") from exc
    if max(image.size) > config.MAX_DIMENSION:
        image.thumbnail((config.MAX_DIMENSION, config.MAX_DIMENSION), Image.Resampling.LANCZOS)
    return image


def _observe(image, analysis, report, review):
    """Optional VLM step. Returns (observation, invoked, error, report)."""
    try:
        observation = get_visual_observer().observe(
            original_image=image,
            evidence_crop=analysis["evidence_crop"],
            artifact_category=report["artifact_category"],
        )
        invoked = bool(observation and observation.strip())
        observation = observation if invoked else None
        return observation, invoked, None, build_forensic_report(analysis["cv_result"], vlm_observation=observation)
    except Exception as exc:  # the independent CV result stays available if Qwen fails
        error = f"Experimental VLM generation failed ({type(exc).__name__}). The independent CV results are unaffected."
        return None, False, error, report


def analyze_sync(image, include_vlm):
    with _MODEL_LOCK:
        start = time.perf_counter()
        analysis = analyze_image(image, get_cv_pipeline(), observer=None)
        cv = analysis["cv_result"]
        review = summarize_evidence(cv)
        report = analysis["forensic_report"]
        observation, vlm_invoked, vlm_error = None, False, None

        if include_vlm and not config.VLM_ENABLED:
            vlm_error = VLM_DISABLED_MESSAGE
        elif include_vlm and report["evidence_available"] and review["has_candidate"]:
            observation, vlm_invoked, vlm_error, report = _observe(image, analysis, report, review)

        text = presentation.report_text(report, review, include_vlm, config.VLM_ENABLED, vlm_error)
        return presentation.analysis_response(
            image=image,
            cv=cv,
            report=report,
            review=review,
            evidence_crop=analysis["evidence_crop"],
            text=text,
            observation=observation,
            vlm_invoked=vlm_invoked,
            vlm_error=vlm_error,
            seconds=round(time.perf_counter() - start, 3),
        )
