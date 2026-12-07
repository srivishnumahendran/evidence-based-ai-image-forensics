# TraceLens — Build Status

**Last updated:** 2026-12-07 · **Current milestone:** 2 (browser journey, source control, Docker Compose)

| Area | Status |
|---|---|
| Milestone 1: image → backend → model → result (native Intel Mac, CPU) | ✅ Done |
| Browser journey through the real dashboard (headless Chrome) | ✅ 35/35 checks pass (one bug found and fixed) |
| Liveness vs readiness (`/api/health` vs `/api/ready`) | ✅ Implemented and verified natively |
| Local Git baseline linked to GitHub history | ✅ Done (local only, nothing pushed) |
| Dockerfile / `.dockerignore` / `compose.yaml` | ✅ Written and statically validated |
| **Docker build, run, restart, container checks** | ⛔ **NOT RUN: no Docker runtime on this Mac** |

Detailed numbers and raw results: [EVIDENCE.md](EVIDENCE.md). Concepts to study: [LEARNING_BACKLOG.md](LEARNING_BACKLOG.md).

---

## Launch commands

### A. Native (works today)

```bash
cd ~/Projects/ai_image_forensics_improved
# first time only (see Milestone 1 notes below): python3.12 -m venv .venv && .venv/bin/pip install -r requirements-cpu-macos-intel.txt && npm --prefix frontend ci
npm --prefix frontend run build
TRACELENS_WARMUP=1 .venv/bin/python -m uvicorn api_server:app --host 127.0.0.1 --port 8502 --workers 1
```

Open **http://127.0.0.1:8502/**. To stop the server, press `Ctrl+C`, or run `kill $(lsof -t -i :8502 -sTCP:LISTEN)`.

### B. Docker Compose (once Docker is installed)

```bash
cd ~/Projects/ai_image_forensics_improved
kill $(lsof -t -i :8502 -sTCP:LISTEN) 2>/dev/null   # free the port if the native server is running
docker compose up --build -d                        # build + start
docker compose ps                                   # wait for STATUS "(healthy)" = models ready
open http://127.0.0.1:8502/
docker compose logs -f tracelens                    # logs
docker compose down                                 # stop
bash scripts/verify_docker.sh                       # full verification → outputs/api/docker_verify_<ts>/
```

### URLs

| URL | Meaning |
|---|---|
| http://127.0.0.1:8502/ | Dashboard |
| http://127.0.0.1:8502/api/health | **Liveness**: the process answers HTTP. It does **not** mean the models are loaded. |
| http://127.0.0.1:8502/api/ready | **Readiness**: 200 only after both checkpoints have loaded **and** one full inference has succeeded, otherwise 503 with `state` (`not_started`, `warming_up` or `failed`). |
| http://127.0.0.1:8502/docs | FastAPI interactive docs |

### Settings (environment variables)

| Variable | Default | Effect |
|---|---|---|
| `TRACELENS_ENABLE_VLM` | `0` | `1` re-enables Qwen (CUDA GPU and model cache required) |
| `TRACELENS_WARMUP` | `0` natively, `1` in Docker | Loads the models and runs one inference at startup, so `/api/ready` becomes 200 before the first user arrives |

---

## Docker runtime: install step (blocker)

There is no Docker, Colima or Podman on this Mac. The local Homebrew is too old to know the Docker formulae (`brew info --cask` is unsupported), so use the official installer:

1. Download **Docker Desktop for Mac with Intel chip**: https://desktop.docker.com/mac/main/amd64/Docker.dmg
   It requires a supported macOS (the current and two previous majors; macOS 15.7 qualifies) and at least 4 GB of RAM (this Mac has 32 GB). It is free for personal, educational and non-commercial open-source use.
2. Open the DMG, drag Docker to Applications, launch it once and accept the terms.
3. Check the install: `docker version && docker compose version`
4. Run `bash scripts/verify_docker.sh` and report the result. That completes Milestone 2's container checks.

---

## Changes in Milestone 2

| File | Change | Why |
|---|---|---|
| `frontend/src/App.tsx` | Added `vlm_error` to the response type. The VLM card now shows the server's `vlm_error` when present. | **Bug found by the browser test:** with VLM requested on a VLM-disabled server, the card said "insufficient localised evidence, or generation unavailable", which misstates the cause. Backup: `frontend/src/App.tsx.before_tracelens_m2.bak` |
| `api_server.py` | Added `/api/ready`, a readiness state machine, optional startup warm-up (`TRACELENS_WARMUP`) using FastAPI `lifespan`, and a `readiness` field in `/api/health` | Separates "server alive" from "models loaded and inference ready". Inference code is unchanged. Backup: `report_archive/api_backups/api_server.before_tracelens_m2.py` |
| `Dockerfile` (new) | 3 stages: `node:24.20.0-bookworm-slim` builds `frontend/dist`; `python:3.12.16-slim-bookworm` builds a venv; a slim runtime image runs as a non-root user with a healthcheck on `/api/ready` and 1 uvicorn worker | Single-image frontend and API |
| `.dockerignore` (new) | Allow-list: only the Dockerfile, requirements, `api_server.py`, `src/`, `frontend/` (without `node_modules`/`dist`) and the **two** inference checkpoints | Context of about 45 MB instead of the whole research folder. No secrets, outputs or archives. |
| `compose.yaml` (new) | One `tracelens` service on `127.0.0.1:8502`, VLM off, warm-up on, 2 GB memory limit, `restart: unless-stopped`, healthcheck | No PostgreSQL or Redis, because no feature needs them yet |
| `requirements-docker.txt` (new) | Direct pins for the Linux CPU runtime: `torch==2.8.0+cpu`, `torchvision==0.23.0+cpu` (PyTorch CPU index) and only the packages that `import api_server` actually loads | Separate from the Mac-only file (torch 2.2.2) |
| `requirements-docker.lock.txt` (new) | All 70 transitive packages pinned for linux/x86_64 with CPython 3.12, resolved with pip's cross-platform resolver; no `nvidia-*` packages | Reproducible image builds |
| `tests/e2e/dashboard_journey.mjs`, `package.json`, `package-lock.json` (new) | Headless-Chrome journey (`playwright-core` 1.49.1, using the installed Chrome, no browser download) | Repeatable browser verification |
| `tests/e2e/verify_api.py` (new) | Standard-library black-box checks: liveness, readiness, assets, baseline regression with tolerance, latency, VLM-disabled, invalid inputs | Same checks run natively and against Docker |
| `scripts/verify_docker.sh` (new) | Build → cold start timing → memory sampling during inference → API and browser checks → restart → re-verify | Runs as soon as Docker exists |
| `.gitignore` | Replaced the stale local copy with GitHub's published version, plus `frontend/dist/`, `/outputs/api/` and `tests/e2e/node_modules/` | Backup: `report_archive/gitignore.local_before_tracelens_m2` |

Unchanged: checkpoints, thresholds, model code, `src/`, inference behaviour, research outputs, `requirements.txt`.

Milestone 1 changes (still in place): `requirements-cpu-macos-intel.txt`, `.venv/`, `TRACELENS_ENABLE_VLM` switch, a reinstalled `frontend/node_modules`.

---

## Verification summary (details in EVIDENCE.md)

| Check | Native (Intel Mac) | Docker |
|---|---|---|
| Browser journey: preview, loading state, result, evidence views, VLM message, invalid uploads, console and network | ✅ 35/35 | ⛔ not run |
| API checks (`verify_api.py`): liveness, readiness, assets, regression, invalid inputs | ✅ 31/31, 0 warnings | ⛔ not run |
| `pytest -q` (existing suite) | ✅ 17 passed | ⛔ not run (pytest is not in the runtime image) |
| Lint (`npm run lint`) | ✅ clean | n/a |
| Prediction regression vs the SageMaker GPU baseline (tolerance 1e-3) | ✅ max abs diff 7.7e-7 | ⛔ not run |
| Readiness 503 → 200 transition | ✅ both with and without warm-up | ⛔ not run |
| Container restart | n/a | ⛔ not run |
| Compose YAML parses; all `COPY` sources exist; Linux lock resolves as constraints; Linux esbuild/rollup binaries in the npm lock | ✅ static checks only | |

**Measured natively (Intel Mac, CPU, 12 threads):** cold first request 1.64 s; warm requests about 1.30 s (median of 5: 1.315 s); startup to ready with warm-up about 6 s. Process memory: 419 MB idle before loading the models, 633 MB after the first inference, 697 MB after 6 inferences. Container memory has **not** been measured.

---

## Source control

- The project folder had no `.git`, and neither did its parent folders. It **is** a working copy of `github.com/srivishnu06/evidence-based-ai-image-forensics`: of the 264 files on `main`, 262 were byte-identical. The other 2 were `.gitignore` (the local copy was stale) and `api_server.py` (only my Milestone 1 edit; the GitHub copy is identical to the pre-M1 backup). No file exists only on GitHub.
- The baseline was created in place without touching any file: `git init` → fetch history (from a scratch clone, so the 630 MB was not downloaded twice) → `git reset origin/main` (a *mixed* reset, which moves Git's pointers only). The size and modification time of every file were compared before and after, and they were identical.
- Local `main` = `origin/main` = `1bd1517`. The TraceLens work is committed on local branch **`tracelens/dev`**. **Nothing has been pushed.**

### Reconciling with GitHub (plan, not yet done)

1. Review locally: `git log --stat main..tracelens/dev`.
2. When ready, push the branch (about 110 KB of text, no binaries): `git push -u origin tracelens/dev`, then open a PR into `main` on GitHub. No force-push and no history rewrite.
3. **Large files:** the GitHub repo already contains 17 checkpoints (about 380 MB as plain Git blobs; each is under GitHub's 100 MB per-file limit) plus research outputs, which makes the clone 630 MB. Do not add more binaries. The Docker image needs only 2 checkpoints (44 MB). For deployment, ship them in the image built from the repo, or later from S3 or GitHub Release assets. Moving the existing checkpoints to Git LFS would require rewriting published history, so that is your decision to make later; it is not needed now.
4. Kept local and git-ignored on purpose: `report_archive/`, `*.zip`, `*.bak`/`*.before_*`, extra READMEs, `.venv`, `node_modules`, `frontend/dist`, `outputs/api/`.

---

## Blockers and known issues

1. ⛔ **No Docker runtime.** Install Docker Desktop (above), then run `scripts/verify_docker.sh`. Until then, every Docker check is "not run".
2. The image has **not been built**, so these assumptions are unverified: `python:3.12.16-slim` needs no extra apt packages for opencv-headless, PyAV or torch (their wheels bundle their native libraries), and torch 2.8 reproduces the baseline on Linux. The tolerance check will report any drift.
3. The runtime image still installs `datasets`, `pyarrow`, `pandas` and `qwen-vl-utils`, because `src/inference/pipeline.py` and `src/vlm/grounded_pipeline.py` import them at module load. Making those imports lazy would shrink the image (a future optimisation; it is not a correctness problem).
4. The lockfile is **x86_64 only**. AWS Graviton (arm64) would need a second lock.
5. `uvicorn` binds to `0.0.0.0` inside the container, but Compose publishes only on `127.0.0.1`. AWS will need a deliberate exposure decision (a reverse proxy with TLS).
6. Upload size is limited only inside the app (it reads up to 20 MB). Add a proxy-level body limit on AWS.

---

## Next step

**Finish Milestone 2 (needs you):** install Docker Desktop, run `bash scripts/verify_docker.sh`, and send me the final summary it prints. I'll fix anything it surfaces.

**Milestone 3, the first deployment milestone (planning only; no provisioning until you approve):**
- Choose the instance from container memory measured under Docker (expected under 1 GB, so a 2 vCPU / 4 GB x86 instance, such as a t3.medium, is a candidate).
- Push the image to ECR, or build it on the host.
- Run Compose on one EC2 host behind Caddy for automatic TLS, with a security group that allows only 80/443, upload limits and access logs.
- Write a cost estimate and a teardown plan before anything is created.

---

## Milestone 1 notes (kept for reference)

- Intel Mac: PyTorch has no x86_64 macOS wheels after 2.2.2, so the native environment uses `requirements-cpu-macos-intel.txt`. The checkpoints are real binaries (not LFS pointers) and load under `strict=True` **and** under `weights_only=True`, which is safe for torch ≥ 2.6.
- The copied `frontend/node_modules` was broken (`.bin/tsc` was not a symlink) and was regenerated with `npm ci`.
