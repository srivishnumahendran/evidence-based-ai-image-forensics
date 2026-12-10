"""Turn raw model outputs into the JSON the frontend renders: images, scores, report text.

Nothing here changes a prediction; it only formats what the saved checkpoints produced.
"""

import base64
import io

import cv2
import numpy as np
from PIL import Image

from src.constants import ARTIFACT_DISPLAY_NAMES, ARTIFACT_LABELS

CATEGORY_NAMES = [ARTIFACT_DISPLAY_NAMES[label] for label in ARTIFACT_LABELS]

# Fixed colour stops from low (navy) to high (red). The same 0..1 scale is used for every
# image, so weak patch scores are never rescaled to look strong.
_LEVELS = np.array([0, 0.25, 0.50, 0.75, 1], dtype=np.float32)
_COLOURS = np.array(
    [[19, 43, 82], [46, 136, 183], [99, 197, 191], [231, 181, 82], [215, 74, 82]],
    dtype=np.float32,
)


def image_data_uri(image):
    buffer = io.BytesIO()
    image.convert("RGB").save(buffer, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")


def build_visible_evidence_views(image, cv):
    """Return (probability map, region outlines, peak probability, localisation threshold)."""
    selected_idx = CATEGORY_NAMES.index(cv["strongest_artifact"])
    heat = np.asarray(cv["patch_probabilities"][selected_idx], dtype=np.float32)
    if heat.shape != (14, 14) or not np.isfinite(heat).all():
        raise ValueError("Unexpected or non-finite CV spatial probabilities")
    heat = np.clip(heat, 0, 1)

    rendered = np.stack([np.interp(heat, _LEVELS, _COLOURS[:, channel]) for channel in range(3)], axis=-1).astype(
        np.uint8
    )
    heat_only = Image.fromarray(rendered).resize(image.size, Image.Resampling.NEAREST)

    # Outline grid cells AT OR ABOVE the calibrated spatial threshold. These are
    # probability-map regions, not verified defects.
    cutoff = float(cv["localization_threshold"])
    mask_small = Image.fromarray((heat >= cutoff).astype(np.uint8) * 255)
    mask_large = np.asarray(mask_small.resize(image.size, Image.Resampling.NEAREST)).copy()
    contours, _ = cv2.findContours(mask_large, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    boundaries_bgr = cv2.cvtColor(np.asarray(image.convert("RGB")), cv2.COLOR_RGB2BGR)
    thickness = max(2, min(image.size) // 150)
    if contours:
        cv2.drawContours(boundaries_bgr, contours, -1, (15, 23, 40), thickness + 3)
        cv2.drawContours(boundaries_bgr, contours, -1, (65, 230, 255), thickness)
    boundaries = Image.fromarray(cv2.cvtColor(boundaries_bgr, cv2.COLOR_BGR2RGB))
    return heat_only, boundaries, float(heat.max()), cutoff


def artifact_rows(cv):
    scores, flags, thresholds = cv["artifact_scores"], cv["artifact_detected"], cv["artifact_thresholds"]
    return [
        {
            "name": name,
            "score": float(scores[name]),
            "threshold": float(thresholds[i]),
            "flagged": bool(flags[name]),
        }
        for i, name in enumerate(CATEGORY_NAMES)
    ]


def report_text(report, review, include_vlm, vlm_enabled, vlm_error):
    text = report["report"]
    if not include_vlm and report["evidence_available"]:
        text = text.replace(
            "No visual observation is available.",
            "Experimental VLM observation was not requested.",
        )
    if vlm_error:
        text += "\n\nVLM STATUS\n" + vlm_error
    if include_vlm and vlm_enabled and not review["has_candidate"]:
        text += "\n\nVLM STATUS\nNo flagged category with extracted spatial candidates; visual observation was skipped."
    return text + "\n\nEVIDENCE RELIABILITY (AUTOMATED, UNVERIFIED)\n" + review["summary"]


def analysis_response(*, image, cv, report, review, evidence_crop, text, observation, vlm_invoked, vlm_error, seconds):
    probability_map, boundaries, peak, cutoff = build_visible_evidence_views(image, cv)
    return {
        "verdict": report["verdict"],
        "ai_probability": float(cv["ai_probability"]),
        "auth_threshold": float(cv["auth_threshold"]),
        "artifact_category": report["artifact_category"],
        "artifact_score": float(cv["strongest_artifact_probability"]),
        "artifact_flagged": bool(report["artifact_flagged"]),
        "evidence_regions": int(report["evidence_regions"]),
        "evidence_review": review,
        "artifact_scores": artifact_rows(cv),
        "evidence_image": image_data_uri(cv["evidence_overlay"]),
        "evidence_probability_map": image_data_uri(probability_map),
        "evidence_boundaries": image_data_uri(boundaries),
        "evidence_peak_probability": peak,
        "localization_threshold": cutoff,
        "evidence_crop": image_data_uri(evidence_crop) if evidence_crop is not None else None,
        "report": text,
        "vlm_observation": observation,
        "vlm_invoked": vlm_invoked,
        "vlm_error": vlm_error,
        "inference_seconds": seconds,
        "processed_image_width": image.width,
        "processed_image_height": image.height,
    }
