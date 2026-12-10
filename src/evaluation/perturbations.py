"""Deterministic image perturbations for the Stage 1 robustness protocol.

Definitions follow docs/ROBUSTNESS_PROTOCOL.md exactly. Each perturbation takes a decoded
8-bit RGB PIL image and returns a new 8-bit RGB PIL image; the input is never modified.
They run before the detector's unchanged preprocessing, one at a time (never chained).
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from io import BytesIO

import numpy as np
from PIL import Image, ImageFilter

PROTOCOL_TAG = "tracelens-robustness-v1"

# The fixed condition grid from the protocol: condition ID -> --perturbation spec.
PROTOCOL_CONDITIONS = {
    "clean": "none",
    "jpeg_q90": "jpeg:90",
    "jpeg_q70": "jpeg:70",
    "jpeg_q50": "jpeg:50",
    "resize_max256": "resize:256",
    "resize_max128": "resize:128",
    "resize_max64": "resize:64",
    "blur_r0.5": "blur:0.5",
    "blur_r1.0": "blur:1.0",
    "blur_r2.0": "blur:2.0",
    "noise_s0.01": "noise:0.01",
    "noise_s0.03": "noise:0.03",
    "noise_s0.05": "noise:0.05",
    "brightness_x0.7": "brightness:0.7",
    "brightness_x1.3": "brightness:1.3",
}

KINDS = ("none", "jpeg", "resize", "blur", "noise", "brightness")


def _check_rgb(image: Image.Image) -> None:
    if not isinstance(image, Image.Image) or image.mode != "RGB":
        raise TypeError("perturbations expect a decoded RGB PIL image")


def image_identifier(image: Image.Image) -> str:
    """Stable content identifier: SHA-256 of the size prefix and the decoded RGB bytes."""
    _check_rgb(image)
    digest = hashlib.sha256(f"{image.width}x{image.height}|".encode())
    digest.update(image.tobytes())
    return digest.hexdigest()


def per_image_seed(image_id: str, seed: int) -> int:
    """Deterministic 64-bit seed from the run seed and image identifier (not Python's hash())."""
    material = f"{PROTOCOL_TAG}|seed={int(seed)}|{image_id}".encode()
    return int.from_bytes(hashlib.sha256(material).digest()[:8], "big")


def jpeg_recompress(image: Image.Image, quality: int) -> Image.Image:
    _check_rgb(image)
    buf = BytesIO()
    image.save(buf, format="JPEG", quality=int(quality), subsampling=2, optimize=False, progressive=False)
    buf.seek(0)
    with Image.open(buf) as decoded:
        return decoded.convert("RGB")


def cap_longest_edge(image: Image.Image, max_edge: int) -> Image.Image:
    _check_rgb(image)
    w, h = image.size
    long, short = max(w, h), min(w, h)
    if long <= max_edge:
        return image.copy()
    new_short = max(1, (2 * short * max_edge + long) // (2 * long))
    size = (max_edge, new_short) if w >= h else (new_short, max_edge)
    return image.resize(size, resample=Image.Resampling.BICUBIC, reducing_gap=None)


def gaussian_blur(image: Image.Image, radius: float) -> Image.Image:
    _check_rgb(image)
    return image.filter(ImageFilter.GaussianBlur(radius=float(radius)))


def adjust_brightness(image: Image.Image, factor: float) -> Image.Image:
    _check_rgb(image)
    x = np.asarray(image, dtype=np.float64)
    out = np.clip(np.rint(x * float(factor)), 0, 255).astype(np.uint8)
    return Image.fromarray(out)


def add_gaussian_noise(image: Image.Image, sigma: float, seed: int) -> Image.Image:
    _check_rgb(image)
    x = np.asarray(image, dtype=np.float64) / 255.0
    rng = np.random.default_rng(per_image_seed(image_identifier(image), seed))
    z = rng.standard_normal(size=x.shape, dtype=np.float64)
    out = np.rint(np.clip(x + float(sigma) * z, 0.0, 1.0) * 255.0).astype(np.uint8)
    return Image.fromarray(out)


@dataclass(frozen=True)
class Perturbation:
    """One validated condition. Picklable, so it works with DataLoader workers."""

    kind: str
    value: float | None = None
    seed: int = 42

    def __post_init__(self):
        if self.kind not in KINDS:
            raise ValueError(f"Unknown perturbation {self.kind!r}; expected one of {KINDS}")
        if self.kind == "none":
            if self.value is not None:
                raise ValueError("'none' takes no value")
            return
        if self.value is None or not np.isfinite(self.value):
            raise ValueError(f"{self.kind!r} needs a finite numeric value")
        v = self.value
        if self.kind == "jpeg" and not (float(v).is_integer() and 1 <= v <= 95):
            raise ValueError(f"JPEG quality must be an integer from 1 to 95, got {v}")
        if self.kind == "resize" and not (float(v).is_integer() and v >= 1):
            raise ValueError(f"Longest-edge cap must be a positive integer, got {v}")
        if self.kind in ("blur", "noise", "brightness") and not v > 0:
            raise ValueError(f"{self.kind} value must be > 0, got {v}")

    @property
    def spec(self) -> str:
        if self.kind == "none":
            return "none"
        v = int(self.value) if self.kind in ("jpeg", "resize") else self.value
        return f"{self.kind}:{v}"

    def __call__(self, image: Image.Image) -> Image.Image:
        if self.kind == "none":
            _check_rgb(image)
            return image.copy()
        if self.kind == "jpeg":
            return jpeg_recompress(image, int(self.value))
        if self.kind == "resize":
            return cap_longest_edge(image, int(self.value))
        if self.kind == "blur":
            return gaussian_blur(image, self.value)
        if self.kind == "brightness":
            return adjust_brightness(image, self.value)
        return add_gaussian_noise(image, self.value, self.seed)

    def describe(self) -> dict:
        return {
            "spec": self.spec,
            "kind": self.kind,
            "value": self.value,
            "seed": self.seed,
            "protocol": "docs/ROBUSTNESS_PROTOCOL.md",
            "protocol_tag": PROTOCOL_TAG,
        }


def parse_perturbation(spec: str, seed: int = 42) -> Perturbation:
    """Parse 'none' or 'KIND:VALUE' (e.g. 'jpeg:90', 'noise:0.01')."""
    if not isinstance(spec, str) or not spec.strip():
        raise ValueError("perturbation spec must be a non-empty string")
    spec = spec.strip().lower()
    if spec == "none":
        return Perturbation("none", None, seed)
    kind, sep, raw = spec.partition(":")
    if not sep or not raw:
        raise ValueError(f"Expected 'none' or KIND:VALUE, got {spec!r}")
    try:
        value = float(raw)
    except ValueError as exc:
        raise ValueError(f"Perturbation value must be numeric, got {raw!r}") from exc
    return Perturbation(kind, value, seed)
