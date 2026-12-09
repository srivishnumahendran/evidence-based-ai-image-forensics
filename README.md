# TraceLens

**Look closer at how an image was made.** TraceLens is a web app that estimates whether an image is AI-generated and shows the visual evidence behind the estimate: which artifact categories score highly, and where in the image the evidence model looks. A person can then judge the result instead of trusting a single number.

> **Research prototype.** Predictions and highlighted regions are model outputs, not proof of an image's origin. Do not use TraceLens as a forensic certification service.

**Live demo:** <https://16.178.65.23/> · verified on 2026-12-07 with normal certificate validation (`tests/e2e/verify_public.sh`). It runs on a single small CPU server, so an analysis takes about 2 seconds and only two can be in progress at once. The certificate is a short-lived (about 6-day) Let's Encrypt certificate for the IP address. Caddy is set to renew it automatically; the first production renewal is due before 14 December 2026 (AEDT) and is checked by hand; if the demo is down, see [docs/BUILD_STATUS.md](docs/BUILD_STATUS.md).

![TraceLens result view: model prediction, artifact signal, candidate regions and side-by-side evidence](docs/screenshots/after/desktop-result.png)

<p>
  <img alt="TraceLens in dark mode" src="docs/screenshots/after/desktop-dark.png" width="64%">
  <img alt="TraceLens on a phone" src="docs/screenshots/after/mobile.png" width="26%">
</p>

## What it does

1. **Prediction.** A DeiT-Tiny classifier (Stage 1) gives an *AI-generated model score* and a verdict against a fixed, validated threshold.
2. **Candidate evidence.** A separate region-aware DeiT-Tiny model (Stage 2) scores seven artifact categories (edge/shape, texture, colour, symbol/text, semantic, commonsense, physics), each against its own calibrated threshold. It also produces a 14 × 14 spatial probability map. The app shows an overlay, the probability map on a fixed scale, outlines of cells above the localisation threshold, and an unaltered crop.
3. **Language observation (optional, experimental).** On a GPU server, Qwen2.5-VL can describe the crop. It never changes the prediction. It is **off** in the CPU deployment.

The three outputs are kept visibly separate in the UI and in the downloadable report. Stage 2 does not explain Stage 1, and neither proves origin.

## Quick start

**Docker (any OS, CPU):**

```bash
docker compose up --build -d          # first build takes a few minutes
open http://127.0.0.1:8502/           # container is "healthy" once the models are loaded and a test inference has passed
```

**Native on macOS/Linux (Python 3.12, Node 20+):**

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements-cpu-macos-intel.txt     # Intel Mac; on Linux use requirements-docker.txt (+ -c requirements-docker.lock.txt)
npm --prefix frontend ci && npm --prefix frontend run build
TRACELENS_WARMUP=1 uvicorn api_server:app --host 127.0.0.1 --port 8502 --workers 1
```

**Frontend development:** run the backend as above, then `npm --prefix frontend run dev`. Vite forwards `/api` to `127.0.0.1:8502`.

The GPU research setup (training, Qwen, SageMaker) is documented in [docs/research/handover/HANDOVER_GUIDE_2026-10-20.md](docs/research/handover/HANDOVER_GUIDE_2026-10-20.md).

## Architecture

```
Browser (React + TypeScript)
   │  HTTPS
   ▼
Caddy 2.11  (public deployment: Let's Encrypt certificate for the server's IP; HTTP→HTTPS; 25 MB body cap)
   │  HTTP on a private Docker network
   ▼
FastAPI + uvicorn (1 worker)  ── serves the built React app at /  and the JSON API at /api
   │  thread pool, one analysis at a time (model lock); at most 2 in flight; 20/min per visitor
   ▼
PyTorch CPU: Stage 1 DeiT-Tiny detector + Stage 2 region model (loaded once, warmed up at start)
```

Uploads exist only for the duration of the request: in memory, or in a temporary file for uploads over 1 MB (the web framework's upload spooling), deleted when the request ends. The app stores no images or results and has no database. Server logs record client IP addresses and request times. `/api/health` reports liveness and capabilities; `/api/ready` returns 200 only after the models are loaded **and** a complete inference has succeeded.

## Repository layout

| Path | Contents |
|---|---|
| `frontend/` | React 19 + TypeScript UI ([frontend/README.md](frontend/README.md)) |
| `server/` | Web service: `config`, `guards` (rate limit, in-flight cap), `inference` (model loading, decoding), `presentation` (response and evidence images), `readiness`, `routes`, `app` |
| `api_server.py` | Compatible entry point (`uvicorn api_server:app`) |
| `src/` | Research code: models, training, evaluation, evidence extraction, report builder, optional VLM |
| `checkpoints/` | Trained weights. Only the two production checkpoints are shipped in the image |
| `tests/` | `pytest` unit, API and inference-regression tests; `e2e/` black-box API, browser and request-behaviour tests; `deploy/` watchdog scenarios |
| `deploy/lightsail/` | AWS Lightsail deployment: Compose stack, Caddyfile, provisioning, shipping, watchdog, [RUNBOOK](deploy/lightsail/RUNBOOK.md) |
| `docs/` | [Build status](docs/BUILD_STATUS.md), [evidence log](docs/EVIDENCE.md), architecture, recorded results, [research record](docs/research/README.md) |
| `outputs/` | Saved research outputs. Names such as `stepNN_*` are historical; see the research record |

## Models, checkpoints and provenance

| Checkpoint | Role | SHA-256 |
|---|---|---|
| `checkpoints/deit_tiny_detector.pt` | Stage 1 detector, threshold 0.514108 | `40a30bf116466afcd6a402e2d51b61607f69f811fa46b351bfe6459082858127` |
| `checkpoints/deit_region_calibrated.pt` | Stage 2 region model (epoch 21, best spatial AP), category thresholds `[0.53, 0.16, 0.53, 0.82, 0.13, 0.57, 0.2]`, localisation threshold 0.14 | `e34135cec2b346050e9c35831e121566318af95969dfdd200d89974045dbc5fc` |

Both load with `strict=True` and `weights_only=True`. TraceLens did not retrain or change any model, threshold or prediction. CPU inference reproduces the saved GPU predictions for the two baseline images within 1e-3 (exact verdict, category and region count), and every test run checks this.

## Evaluation and limitations

Recorded on saved SageMaker runs (details and caveats: [docs/REPORT_RESULTS.md](docs/REPORT_RESULTS.md)):

- **Stage 1 (Tiny-GenImage):** DeiT-Tiny AUROC 0.9725 on internal validation. On the separate evaluation: AUROC 0.9458, accuracy 0.8766, and **AUROC 0.8740 on generators withheld from training** (Midjourney, Wukong).
- **Stage 2 (X-AIGD):** global spatial AP 0.2257, pointing accuracy 0.4046 and artifact macro F1 0.4449 on a 138-image internal validation split, which was also used for checkpoint and threshold selection. Rare categories (colour 7, physics 9, commonsense 13 positives) are unreliable.
- **VLM:** qualitative only. It has produced unsupported claims (e.g. a "headless" statue), so it is experimental and off by default.

Known limits: unseen generators, edited or recompressed photos, and images far from the training distribution. A Stage 1 sensitivity test on synthetic degradations (2026-12-09) gave these AUROC drops: about 0.10–0.25 under JPEG recompression (quality 90–50), up to 0.25 for withheld generators under added noise. Strong downscaling (≤128 px) or blur makes most real photos score as AI-generated. Real and fake test images also differ in format and size, so part of the detector's signal may be compression or size cues ([details](docs/REPORT_RESULTS.md)). Stage 2 on clean X-AIGD test images (2026-12-09, a split inspected during development, 8 of 13 generators unseen) gave artifact-category macro F1 0.38 and spatial AP 0.20, with the peak cell inside the annotation for 35 % of annotated maps. The evidence regions are coarse 14 × 14 candidates, not precise localisation, and some category thresholds fire on most images. Stage 2 robustness has not been tested. Scores are not calibrated probabilities. No independent external validation has been done. Which files support each figure, and what a robustness evaluation still needs: [docs/RESEARCH_AUDIT.md](docs/RESEARCH_AUDIT.md).

## API

| Endpoint | Description |
|---|---|
| `GET /api/health` | Liveness, version, device, `vlm_enabled`, readiness state, limits |
| `GET /api/ready` | 200 when the models are loaded and an inference has succeeded, otherwise 503 with `state` |
| `POST /api/analyze` | `multipart/form-data`: `file` (PNG/JPEG/WebP, ≤ 20 MB, ≤ 20 MP), `include_vlm` (bool). Returns the verdict, scores, thresholds, seven artifact scores, evidence images (data URLs), report and timings. Errors: 400 undecodable/empty, 413 too large, 415 type, 429 busy or rate-limited (`Retry-After`), 500 inference failure (no internals leaked) |

```bash
curl -F file=@outputs/vlm/step78_live_crops/image_17_original.png -F include_vlm=false http://127.0.0.1:8502/api/analyze | head -c 300
```

## Testing

```bash
pip install -r requirements-dev.txt
pytest -q                                   # unit, API and CPU inference regression (uses the real checkpoints)
ruff check server api_server.py tests/test_server.py
npm --prefix frontend run lint && npm --prefix frontend run build
bash scripts/verify_docker.sh               # full container verification and release archive (Docker + Chrome)
```

Browser tests drive the locally installed Google Chrome with `playwright-core` (`npm --prefix tests/e2e ci`):

- `tests/e2e/dashboard_journey.mjs` covers the full journey.
- `tests/e2e/request_behaviour.mjs` covers stale responses, image replacement, "stop waiting", timeout, 429 and network errors.

GitHub Actions ([.github/workflows/ci.yml](.github/workflows/ci.yml)) runs lint, type-check, pytest, the watchdog scenarios and a container build on every push and PR. It uses no cloud credentials.

## Deployment

One AWS Lightsail instance in Sydney (2 GB, 2 vCPU, US$12/month), with Docker Compose running Caddy plus the app, and a publicly trusted Let's Encrypt certificate for the static IP (no domain needed). The image is built and verified locally, then shipped as a checksummed archive. Provisioning, operations, costs, rollback and teardown: [deploy/lightsail/RUNBOOK.md](deploy/lightsail/RUNBOOK.md).

## Contributing

Issues and pull requests are welcome. Please:

- keep model changes separate from app changes;
- never change thresholds or checkpoints without new validation evidence;
- run the tests above;
- keep claims in the UI and docs to what has been measured.

Do not commit credentials, datasets or user images.

## Credits and licence

TraceLens is built on **Evidence-Based AI Image Forensics using Vision-Language Models**, a UTS 32040 Industry Project (2026). The research record is in [docs/research/](docs/research/README.md).

**No licence has been chosen for this repository yet**, so the default "all rights reserved" applies until a `LICENSE` file is added. Third-party components keep their own licences: PyTorch, timm/DeiT, FastAPI, React, Vite, lucide and Caddy, plus Qwen2.5-VL and the Tiny-GenImage and X-AIGD datasets. Check each upstream licence or model or dataset card before reusing weights or data. Ownership questions and the decisions still open are listed in [docs/LICENSING.md](docs/LICENSING.md).
