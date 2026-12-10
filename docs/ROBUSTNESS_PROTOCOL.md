# Stage 1 robustness protocol (fixed 2026-12-09, before any perturbed inference)

This is a **sensitivity evaluation**. It measures how the deployed Stage 1 detector's scores and decisions change under common image degradations. It has **no pass/fail robustness target**. Conditions, parameters, threshold and metrics are fixed here, before any perturbed prediction has been run or seen, and must not be changed or tuned after seeing results. Any later change needs a new, dated protocol version, and its results must be reported separately.

## 1. Fixed inputs

| Item | Value |
|---|---|
| Dataset | The 7,000 official Tiny-GenImage `validation` images used in the reproduced clean baseline: `TheKernel01/Tiny-GenImage` at commit `6fe130484ab982d389a3b3094be38111757ecba3`, the four `data/validation-0000{0..3}-of-00004.parquet` files. Their SHA-256s were re-verified against the ClearML/Hugging Face manifest ([data/provenance/](../data/provenance/), [outputs/baseline_reproduction/](../outputs/baseline_reproduction/README.md)). No other data |
| Checkpoint | `checkpoints/deit_tiny_detector.pt`, SHA-256 `40a30bf116466afcd6a402e2d51b61607f69f811fa46b351bfe6459082858127`, unchanged |
| Decision threshold | `0.5141081809997559`, the full-precision `decision_threshold` stored in the checkpoint (internal validation). It is never re-tuned per condition |
| Seed | `42`. Only the noise conditions are random; see §3.5 |
| Held-out generators | Midjourney (ID 4) and Wukong (ID 8), as in training and the baseline |
| Detector preprocessing | **Unchanged:** `transforms.Resize((224, 224))` (bilinear, antialias on; on a PIL image this is PIL's bilinear resize), `ToTensor`, ImageNet normalisation (`src/datasets/tiny_genimage.py`) |

## 2. Where perturbations are applied

For each image, in this order:

1. Decode the stored image bytes and convert to RGB: `PIL.Image.open(...).convert("RGB")`. This is the existing path, unchanged. It drops the alpha channel of the RGBA ADM PNGs and replicates the 55 greyscale (`L`) real JPEGs into three channels.
2. **Apply exactly one condition** (§3) to this decoded 8-bit RGB image. The result is again an 8-bit RGB PIL image.
3. Run the unchanged detector preprocessing (resize to 224 × 224, tensor, normalise), then the model.

Conditions are **never chained**. Every condition starts from the original decoded image, not from another condition's output. "Pixels", "radius" and "longest edge" below refer to the image **before** detector preprocessing, at its stored resolution. The original images, labels and generator IDs are not modified; perturbations return a new image.

## 3. Conditions (15)

| # | Condition ID | Definition |
|---|---|---|
| 1 | `clean` | Clean control: no perturbation (identity) |
| 2–4 | `jpeg_q90`, `jpeg_q70`, `jpeg_q50` | JPEG recompression at quality 90, 70, 50 |
| 5–7 | `resize_max256`, `resize_max128`, `resize_max64` | Longest edge capped at 256, 128, 64 px |
| 8–10 | `blur_r0.5`, `blur_r1.0`, `blur_r2.0` | Gaussian blur, radius 0.5, 1.0, 2.0 px |
| 11–13 | `noise_s0.01`, `noise_s0.03`, `noise_s0.05` | Additive Gaussian noise, σ 0.01, 0.03, 0.05 on RGB scaled to [0, 1] |
| 14–15 | `brightness_x0.7`, `brightness_x1.3` | Brightness multiplication by 0.7 and 1.3 |

The command-line form is `--perturbation KIND:VALUE` (`none`, `jpeg:90`, `resize:256`, `blur:0.5`, `noise:0.01`, `brightness:0.7`).

### 3.1 JPEG recompression (`jpeg:Q`)
Encode the RGB image in memory with Pillow: `image.save(buf, format="JPEG", quality=Q, subsampling=2, optimize=False, progressive=False)`. `subsampling=2` means 4:2:0 chroma subsampling. The standard libjpeg quantisation tables are scaled by `Q`, with no custom tables, no ICC profile and no EXIF. Then decode with `Image.open(buf).convert("RGB")` and fully load it. The source images are encoded once more, whatever their original format.

### 3.2 Resolution reduction (`resize:L`)
Let `w, h` be the decoded size, `long = max(w, h)` and `short = min(w, h)`.
- If `long <= L`, the image is returned **unchanged** (no upscaling).
- Otherwise the long edge becomes exactly `L`. The short edge becomes `max(1, (2·short·L + long) // (2·long))`, which is `short·L/long` rounded half up using integer arithmetic. Orientation is preserved.
- Resampling: `image.resize((new_w, new_h), resample=Image.Resampling.BICUBIC, reducing_gap=None)`. Pillow's bicubic downscaling widens its kernel with the scale factor, so it is antialiased.

The detector's own preprocessing then resizes the result to 224 × 224 with bilinear interpolation. For caps below 224 this upscales the reduced image; that step is part of the unchanged detector pipeline, not of the condition.

### 3.3 Gaussian blur (`blur:R`)
`image.filter(ImageFilter.GaussianBlur(radius=R))`. Pillow defines the radius as the standard deviation of the Gaussian, in pixels of the stored image. It implements the blur as three passes of an extended box blur and extends edge pixels at the borders.

### 3.4 Brightness multiplication (`brightness:F`)
`x = uint8 RGB as float64`; `out = clip(rint(x · F), 0, 255)` as uint8. `rint` rounds half to even. This is the same as multiplying values on [0, 1] by `F`, clipping to [0, 1] and quantising back to 8 bits. It applies to all three channels equally.

### 3.5 Additive Gaussian noise (`noise:σ`)
- `x = uint8 RGB / 255.0` (float64, shape H × W × 3, row-major).
- **Image identifier:** the SHA-256 hex digest of `f"{width}x{height}|".encode()` followed by the decoded RGB bytes (`image.tobytes()`). It is unique for all 7,000 validation images (checked 2026-12-09, from headers and pixels only, before any perturbed inference).
- **Per-image seed:** `int.from_bytes(sha256(f"tracelens-robustness-v1|seed=42|{image_id}".encode()).digest()[:8], "big")`. This uses a cryptographic hash; Python's `hash()` is not used.
- `z = numpy.random.default_rng(per_image_seed).standard_normal(size=(H, W, 3), dtype=float64)`. The noise is independent for each pixel and channel, so greyscale-origin images get slightly coloured noise.
- `out = rint(clip(x + σ·z, 0, 1) · 255)` as uint8.

The noise therefore depends only on the image content and the seed. It does not depend on batch size, worker count, shuffling or processing order. The same σ uses the same `z` for a given image, so the three noise levels are scaled versions of one draw.

## 4. Metrics (all at the fixed threshold)

For **every** condition:

| Subset | Composition |
|---|---|
| Overall | 7,000 images: 3,500 real + 3,500 fake |
| Seen generators | 6,000 images: the same 3,500 real + 2,500 fake (ADM, BigGAN, GLIDE, SD15, VQDM) |
| Held-out generators | 4,500 images: the same 3,500 real + 1,000 fake (Midjourney, Wukong) |

The seen and held-out subsets **share the same 3,500 real images and are not disjoint**. Changes in real-image behaviour affect both. **SD14 has no validation examples**, so it doesn't appear in any per-generator result.

Reported per condition (the existing `binary_metrics` output from `src/evaluation/metrics.py`):
- AUROC for overall, seen and held-out.
- Accuracy, precision, recall, F1 and the confusion matrix (TN, FP, FN, TP) for each subset.
- **Real-image false-positive rate:** FP / 3,500 real images. It is the same value in all three subsets.
- **Per-generator fake-detection rate:** fraction of each generator's 500 fakes scored ≥ threshold, plus mean fake score.
- **Changes relative to the reproduced clean baseline** ([outputs/baseline_reproduction/](../outputs/baseline_reproduction/README.md)) for each metric above, as signed differences (condition − baseline).
- **Counts and failures:** the number of images evaluated per subset and generator. Any image that fails to decode or perturb **aborts that condition's run**. Nothing is silently skipped; a failed condition is reported as failed, with the error.

**Clean-control check:** the `clean` condition must reproduce the baseline (identical confusion matrices; AUROC within 1e-6). If it doesn't, stop and investigate before interpreting any perturbed condition.

**Interpretation limits**
- **Results are descriptive point estimates.** No significance test or confidence interval is pre-specified. Small differences (a few images out of 3,500) shouldn't be read as meaningful.
- **Real and fake images differ in format and size** in this dataset. Real images are JPEG photos, mostly about 500 px. Fakes are PNGs at fixed sizes per generator: BigGAN 128, ADM/GLIDE/VQDM 256, SD15/Wukong 512, Midjourney 1024. So a condition can act differently on real and fake images. For example, `jpeg_*` re-encodes JPEG reals but first-time-encodes PNG fakes; `resize_max256` reduces real, SD15, Wukong and Midjourney images but leaves ADM, GLIDE, VQDM and BigGAN untouched. Score changes can partly reflect the detector's reliance on format or size cues rather than on generation artefacts. Report this, don't hide it.
- The threshold was chosen on clean internal-validation data. Accuracy-type metrics under perturbation reflect that fixed operating point; AUROC is threshold-free.

## 5. Environment

| Component | Version used for the reproduced baseline (and to be used for the runs) |
|---|---|
| Python | 3.12.7, macOS 15.7.9 x86_64 (Intel), CPU only |
| torch / torchvision / timm | 2.2.2 / 0.17.2 / 1.0.3 |
| numpy | 1.26.4 (`Generator`/PCG64 `standard_normal` stream) |
| Pillow | 11.3.0 with libjpeg-turbo 3.1.1 (libjpeg API 6.2), zlib 1.3.1 |
| datasets / pyarrow / scikit-learn | 4.2.0 / 21.0.0 / 1.9.1 |

**Compatibility note:** `requirements.txt` pins torch 2.8.0 / torchvision 0.23.0, and that pin is **not** changed. PyTorch publishes no macOS x86_64 builds after 2.2.2. On this Intel Mac the clean baseline reproduced with torch 2.2.2 (identical confusion matrices, AUROC within 1e-6), so 2.2.2 is accepted here **for evaluation on this machine only**.

Exact pixel values of JPEG, resize, blur and noise outputs depend on the Pillow/libjpeg-turbo and numpy versions. NumPy doesn't guarantee `Generator` streams across versions. Re-running on other versions may give slightly different perturbed images, so record versions with every run.

## 6. Run layout

One run per condition, each in its own new directory. The evaluator refuses to write where a result already exists:

```
outputs/robustness/stage1/<condition_id>/deit_tiny/final_evaluation.json
outputs/robustness/stage1/<condition_id>/deit_tiny/per_generator_metrics.csv
```

The historical results (`outputs/stage1_evaluation/`) and the baseline reproduction (`outputs/baseline_reproduction/`) are never overwritten. No dataset images or caches are committed.
