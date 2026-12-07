# TraceLens — Verification Evidence

The raw results behind [BUILD_STATUS.md](BUILD_STATUS.md). Every row below was produced by a command that was actually run. A check that was not run is marked **NOT RUN**. Nothing here is estimated or copied from elsewhere, except the baseline, which is the recorded SageMaker output named below.

## Environment

| Item | Value |
|---|---|
| Host | MacBook Pro, Intel x86_64, 12 logical CPUs, 32 GB RAM, macOS 15.7.9 |
| Native Python stack | Python 3.12.7 · torch 2.2.2 (CPU) · torchvision 0.17.2 · timm 1.0.3 · numpy 1.26.4 · fastapi 0.165.2 · uvicorn 0.55.0 |
| Frontend toolchain | Node 24.20.0 · npm 11.19.0 · Vite 7 · React 19 |
| Browser | Google Chrome (installed), driven headless by playwright-core 1.49.1 |
| Docker runtime | **None installed** (`docker`, `colima`, `podman`, `lima` and `nerdctl` are all absent) |
| Docker image (designed, not built) | `node:24.20.0-bookworm-slim` → `python:3.12.16-slim-bookworm` · torch 2.8.0+cpu · torchvision 0.23.0+cpu (70 pinned packages) |

### Checkpoints used for inference

| File | Bytes | SHA-256 | `strict=True` | `weights_only=True` |
|---|---|---|---|---|
| `checkpoints/deit_tiny_detector.pt` | 22,164,633 | `40a30bf116466afcd6a402e2d51b61607f69f811fa46b351bfe6459082858127` | ✅ | ✅ |
| `checkpoints/deit_region_calibrated.pt` | 22,614,239 | `e34135cec2b346050e9c35831e121566318af95969dfdd200d89974045dbc5fc` | ✅ | ✅ |

Both are real zip-format PyTorch files (the header starts with `PK`), not Git LFS pointers. They are byte-identical to the copies in the GitHub repo.

## Baseline and tolerance

**Baseline:** `outputs/vlm/step78_live_crops/summary.json`, recorded on SageMaker (NVIDIA GPU, torch 2.8).

**Rule** (implemented in `tests/e2e/verify_api.py`):
- `verdict`, `artifact_category` and `evidence_regions` must match exactly.
- `ai_probability` and `artifact_score` must satisfy |Δ| ≤ **1e-3**. Any |Δ| above 1e-4 is reported as a warning.

**Why 1e-3:**
- The observed GPU→CPU drift is 1e-7 to 8e-7. That's normal float32 reordering across 12 transformer blocks.
- Linux torch 2.8 (MKL/oneDNN kernels) may differ from macOS torch 2.2.2 (Accelerate) by more than the GPU→CPU drift, so the bound leaves about 1000× headroom.
- The bound stays far below every decision margin in the baseline. The smallest margin is image_0, at |0.0784 − 0.5141| = 0.436. A passing result therefore cannot hide a flipped verdict.
- Any drift is reported numerically and never rounded away.

## Native results (Intel Mac) — 2026-12-07

### API checks: `python3 tests/e2e/verify_api.py http://127.0.0.1:8502` → 31 PASS / 0 FAIL / 0 WARN

| Check | Result | Detail |
|---|---|---|
| Liveness `/api/health` | PASS | 200; `vlm_enabled:false`, `cuda_available:false` |
| Readiness `/api/ready` | PASS | 200; `cv_loaded:true` |
| `GET /`, JS bundle, CSS bundle, favicon | PASS | 200 each; `text/html`, `text/javascript`, `text/css`, `image/svg+xml` |
| image_17 verdict / category / regions | PASS | AI-generated / Edge / shape inconsistency / 1 (all match) |
| image_17 ai_probability | PASS | 0.9669130 vs 0.9669133, Δ = 2.4e-7 |
| image_17 artifact_score | PASS | 0.9620970 vs 0.9620969, Δ = 1.2e-7 |
| image_0 verdict / category / regions | PASS | Authentic / Symbol / text inconsistency / 0 (all match) |
| image_0 ai_probability | PASS | 0.0783802 vs 0.0783798, Δ = 4.0e-7 |
| image_0 artifact_score | PASS | 0.7367669 vs 0.7367661, Δ = 7.7e-7 |
| Evidence images returned as PNG data URIs | PASS | both images |
| 5 warm requests | PASS | 1.332, 1.309, 1.310, 1.315, 1.330 s |
| VLM requested on a VLM-disabled server | PASS | 200 with CV results plus `vlm_error` "Experimental VLM is disabled on this server (CPU deployment)…" |
| `text/plain` upload | PASS | 415 "Upload a PNG, JPEG or WebP image" |
| Empty file | PASS | 400 "The uploaded image is empty" |
| Corrupt PNG bytes | PASS | 400 "Cannot decode the uploaded image" |
| 21 MB upload | PASS | 413 "Image exceeds the 20 MB limit" |
| 5000×5000 PNG (25 MP) | PASS | 413 "Image has too many pixels (20 million maximum)" |
| Missing `file` field | PASS | 422 |
| Still healthy after invalid inputs | PASS | 200 |

### Liveness vs readiness (native)

| Scenario | Observation |
|---|---|
| Warm-up **off**, before any request | `/api/health` 200 at about 5 s after launch; `/api/ready` **503** `{"state":"not_started","cv_loaded":false}` |
| Warm-up off, after the first `/api/analyze` | `/api/ready` 200 `{"state":"ready","cv_loaded":true}` |
| Warm-up **on** (`TRACELENS_WARMUP=1`) | `/api/health` 200 while `/api/ready` was 503 `{"state":"warming_up"}`; ready about 6 s after launch; warm-up inference 0.369 s (256×256 grey image) |

### Latency and memory (native)

Measured with `curl` from the host and `ps -o rss`, using sample image_17 (1248×832 PNG, 1.22 MB).

| Measurement | Value |
|---|---|
| Process start → liveness | ~5 s (warm OS file cache; the first-ever import in Milestone 1 took ~49 s with a cold cache) |
| Cold first `/api/analyze` (warm-up off; includes model load) | 1.64 s |
| First user request after warm-up | 1.37 s |
| Warm requests (6 sequential, warm-up off) | 1.32, 1.31, 1.31, 1.30, 1.30 s |
| Server-reported `inference_seconds` (warm) | ~1.26 s |
| Browser round trip, click → rendered result | 1.6–2.3 s across 3 runs |
| RSS idle, before the models load | 419 MB |
| RSS after the first inference | 633 MB |
| RSS after 6 inferences | 697 MB |

These RSS figures are snapshots between requests, not a peak sampled during inference. The Docker script samples container memory every 0.5 s during inference.

### Browser journey: `node tests/e2e/dashboard_journey.mjs` → 35/35 PASS (final run)

The **first run scored 34/35.** It failed "disabled-VLM reason shown on VLM card": the card said *"VLM not invoked: insufficient localised evidence, or generation unavailable."* even though the server had returned *"Experimental VLM is disabled on this server (CPU deployment)…"*. I fixed this in `frontend/src/App.tsx` (the card now shows `vlm_error` when the server provides it) and re-ran: 35/35, twice.

| Check | Result | Detail |
|---|---|---|
| Page loads; heading rendered | PASS | HTTP 200; "AI Image Forensics" |
| Analyse button disabled before upload; VLM toggle off by default | PASS | |
| Preview shown after file selection | PASS | `blob:` URL image; file name shown in the dropzone |
| Loading state | PASS | spinner, "Analysing...", button disabled |
| Rendered result | PASS | "AI-generated", "AI-generated model score: 96.7%", "1 region", "Edge / shape", 7 artifact rows, badge "CV only" |
| Evidence overlay decoded | PASS | 1248×832 `data:image/png` |
| Evidence views: Probability map, Region outlines, Unaltered crop | PASS | each image decoded; scale and caption shown |
| Compare view opens | PASS | |
| Report sections | PASS | CV authenticity prediction · Stage 2 artifact signal · VLM visual observation · Evidence limitations · Evidence reliability |
| VLM card with VLM off | PASS | "Enable experimental observation before analysis…" |
| VLM card with VLM requested (disabled server) | PASS (after fix) | shows the server's "disabled" reason |
| `.txt` rejected client-side | PASS | "Choose a PNG, JPG or WebP image." |
| Error cleared on next file | PASS | |
| Corrupt PNG → server error shown | PASS | "Cannot decode the uploaded image"; button usable again |
| Empty file → server error shown | PASS | "The uploaded image is empty" |
| File over 20 MB rejected client-side | PASS | "Image must be smaller than 20 MB." |
| Uncaught page errors / failed requests | PASS | none |
| HTTP errors | PASS | only the 2 deliberate 400s |
| Console | PASS | only 2 "Failed to load resource: 400" entries, which are Chrome's log of the deliberate invalid uploads |

Screenshots were reviewed visually: the desktop result page, the region outlines and the 390 px mobile layout all render correctly.

### Other native checks

| Check | Result |
|---|---|
| `PYTHONPATH=. .venv/bin/python -m pytest -q` | PASS: 17 passed |
| `npm --prefix frontend run lint` | PASS: no findings |
| `npm --prefix frontend run build` | PASS: `index-DKXVvVDh.js` (new hash after the App.tsx fix), CSS unchanged |

## Docker results

| Check | Result |
|---|---|
| Image build | **NOT RUN** (no Docker runtime) |
| Container liveness / readiness / Docker health status | **NOT RUN** |
| Frontend assets served from the container | **NOT RUN** |
| Real image regression vs baseline | **NOT RUN** |
| Invalid inputs against the container | **NOT RUN** |
| Browser journey against the container | **NOT RUN** |
| First-request and warm latency in the container | **NOT RUN** |
| Container memory during inference | **NOT RUN** |
| Restart → ready again → re-verify | **NOT RUN** |

**Static checks only (all passed):**
- `compose.yaml` parses.
- Every `COPY` source exists.
- `requirements-docker.txt` resolves for linux/x86_64 + CPython 3.12 using `pip install --dry-run --platform manylinux_2_28_x86_64 --only-binary=:all:`, both alone and with the lock as constraints. The result has 70 packages and no `nvidia-*` packages.
- `frontend/package-lock.json` contains `@esbuild/linux-x64` and `@rollup/rollup-linux-x64-gnu`.
- An emulated `.dockerignore` allow-list gives 61 files and about 45 MB.
- `bash -n scripts/verify_docker.sh` passes.

Run `bash scripts/verify_docker.sh` to fill in this section. Its output goes to `outputs/api/docker_verify_<timestamp>/`.

## Source-control evidence

| Check | Result |
|---|---|
| `.git` in the project or parent folders | None found |
| Remote `srivishnu06/evidence-based-ai-image-forensics` | `main` = `1bd1517`; 3 commits; 264 files; clone 630 MB |
| Remote vs working copy | 262 identical · 2 differ (`.gitignore`, `api_server.py`) · 0 only on GitHub |
| Remote `api_server.py` vs the pre-M1 backup | Byte-identical |
| Working tree after `git init` + mixed reset | Identical size and mtime for every file |
| Secret-pattern scan of files to commit | No matches |
