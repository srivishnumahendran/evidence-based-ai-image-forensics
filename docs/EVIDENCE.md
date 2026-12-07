# TraceLens — Verification Evidence

The raw results behind [BUILD_STATUS.md](BUILD_STATUS.md). Every row below was produced by a command that was actually run. A check that was not run is marked **NOT RUN**. Nothing here is estimated or copied from elsewhere, except the baseline, which is the recorded SageMaker output named below.

## Environment

| Item | Value |
|---|---|
| Host | MacBook Pro, Intel x86_64, 12 logical CPUs, 32 GB RAM, macOS 15.7.9 |
| Native Python stack | Python 3.12.7 · torch 2.2.2 (CPU) · torchvision 0.17.2 · timm 1.0.3 · numpy 1.26.4 · fastapi 0.165.2 · uvicorn 0.55.0 |
| Frontend toolchain | Node 24.20.0 · npm 11.19.0 · Vite 7 · React 19 |
| Browser | Google Chrome (installed), driven headless by playwright-core 1.49.1 |
| Docker runtime | Docker Desktop: Engine 29.10.1 (linux/amd64), Compose v5.8.1; Docker VM with 12 CPUs and 7.75 GiB. The CLI is at `/Applications/Docker.app/Contents/Resources/bin` (not on the default PATH) |
| Docker image (built and verified) | `node:24.20.0-bookworm-slim` → `python:3.12.16-slim-bookworm` · torch 2.8.0+cpu · torchvision 0.23.0+cpu (70 pinned packages) |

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

## Docker results — 2026-12-07

Full run: `bash scripts/verify_docker.sh` → evidence in `outputs/api/docker_verify_20261207_152323/` (git-ignored). Container `tracelens-tracelens-1`, image `tracelens:local`.

### What served the tested URL

Before the run I stopped the native uvicorn (PID 52044, working directory = this project) with SIGTERM; its log ends "Application shutdown complete". Port 8502 was confirmed free. During the API and browser checks, the only listener on `127.0.0.1:8502` was `com.docker.backend` (Docker Desktop's port forwarder). The container log recorded exactly 4 `POST /api/analyze` lines during the browser journey, which matches the journey's 4 analyze requests (valid image, VLM requested, corrupt PNG, empty file).

### Build and image

| Item | Value |
|---|---|
| First build (no cache) | Succeeded on the first attempt in 303 s, including `pip check` inside the build. No fixes were needed. |
| Image size | 2,588 MB (2.41 GiB) unpacked. The Python venv layer is 1.81 GB: torch 718 MB, pyarrow 141 MB, scipy 111 MB, cv2 74 MB, pandas 72 MB, sklearn 49 MB, av 27 MB. Checkpoints 44.8 MB, frontend 0.3 MB. |
| Compressed transfer size | 589 MB (`docker save \| gzip -1`, 26 s) |

### Check results

| Check | Result |
|---|---|
| `verify_api.py` (first run) | **31 PASS / 0 FAIL / 0 WARN** |
| Browser journey against the container | **35/35 PASS** (click → rendered result 1.8 s) |
| `docker compose restart` → liveness 8.8 s, ready 0.9 s later → `verify_api.py` again | **31 PASS / 0 FAIL / 0 WARN** (same container ID, new start time) |
| Docker health status | `healthy` (the healthcheck probes `/api/ready`) |
| Container log | No warnings or tracebacks; graceful shutdown on restart; warm-up logged at 0.8 s and 1.0 s |
| `pytest` inside the container | **NOT RUN**: pytest is not in the runtime image. The black-box regression above covers the inference path; `pytest` passed natively (17 passed). |

### Prediction regression vs SageMaker GPU baseline (tolerance 1e-3; see "Baseline and tolerance")

| Image | Field | Baseline (GPU, torch 2.8) | Container (CPU, torch 2.8.0+cpu) | \|Δ\| |
|---|---|---|---|---|
| image_17 | verdict / category / regions | AI-generated / Edge / shape / 1 | identical | — |
| image_17 | ai_probability | 0.9669133 | 0.9669130 | 2.4e-7 |
| image_17 | artifact_score | 0.9620969 | 0.9620970 | 1.2e-7 |
| image_0 | verdict / category / regions | Authentic / Symbol / text / 0 | identical | — |
| image_0 | ai_probability | 0.0783798 | 0.0783797 | 8.9e-8 |
| image_0 | artifact_score | 0.7367661 | 0.7367663 | 1.8e-7 |

The results were identical after the restart.

### Readiness and latency (container, client-side `curl`/urllib timings)

| Measurement | Value |
|---|---|
| Liveness after `up` / after `restart` | 8.0–8.5 s / 8.8 s |
| Warm-up enabled: `/api/ready` before warm-up finishes | 503 `{"state":"warming_up"}` while `/api/health` was already 200 |
| Ready after liveness (warm-up on) | 0.6 s (warm-up inference 0.76 s); 0.9 s after restart (warm-up 0.98 s) |
| Warm-up disabled: `/api/ready` before any request | 503 `{"state":"not_started","cv_loaded":false}` |
| **True cold first request** (warm-up off, includes model load) | **1.96 s**; then 1.58 s and 1.25 s |
| First real request after warm-up | 2.74 s (first run), 1.26 s (after restart) |
| **Warm requests** (5 sequential) | 1.16, 1.12, 1.27, 1.03, 1.05 s (median **1.12 s**); after restart 1.21–1.25 s (median 1.23 s) |
| Limited to 2 CPUs (`docker run --cpus 2`) | warm-up 3.27 s; requests 1.96, 1.76, 1.60, 1.67, 1.93 s |
| Limited to 1 CPU (`--cpus 1`) | warm-up 12.26 s; requests 3.18, 2.37, 3.11, 3.04, 2.43 s |

### Memory (container)

Every figure below is an observation from this run, not a guaranteed peak. "Kernel peak" is the cgroup v2 `memory.peak` high-water mark, which includes reclaimable page cache.

| Scenario | Method | Value |
|---|---|---|
| Idle after warm-up | `docker stats` | 444.5 MiB / 2 GiB limit |
| During `verify_api.py` (sequential requests) | `docker stats`, **measured interval median 2.01 s** (6 samples over 10.1 s) | min 526, median 550, highest sample **560 MiB** |
| Since restart, after warm-up + 31 checks | kernel `memory.peak` | **593 MiB** |
| Idle after a fresh restart | kernel `memory.peak` / `memory.current` / anon | 484 / 436 / 430 MiB |
| **Worst case allowed by the app:** 4 concurrent 5400×3600 (19.4 MP) JPEG uploads (requests are processed one at a time by the model lock; finished at 3.9, 6.7, 8.9, 11.6 s) | `memory.current` + anon sampled **every 0.11 s** inside the container (221 samples) | highest sample **1036 MiB** (anon 1023 MiB) |
| Same worst case | kernel `memory.peak` | **1146 MiB** |

The earlier 2 s `docker stats` interval is longer than one inference (about 1.1 s), so that sampler could easily miss short spikes. That is why the 0.11 s in-container sampler and the kernel high-water mark were added.

### Production stack (deploy/lightsail/compose.yaml) tested locally

Run as a separate Compose project (`tracelens-deploytest`), with Caddy 2.11.9 in plain-HTTP mode on `127.0.0.1:8088`, then torn down with its own volumes. Other containers and volumes were not touched.

| Check | Result |
|---|---|
| App reachable only through Caddy | PASS: the app container exposes `8502/tcp` with no host binding |
| `verify_api.py` through Caddy | **31 PASS / 0 FAIL / 0 WARN** |
| Browser journey through Caddy | **35/35 PASS** |
| Security headers | `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`; `Server` header removed |
| 30 MB body | 413 from Caddy (before Python) |
| Compression | `Content-Encoding: gzip` applied, but the analysis response only shrank 3,705,488 → 3,657,241 bytes (1.3%): 2.78 MB of PNG inside base64 |
| `HEAD /` | 405 (FastAPI routes are GET-only; this was already the case and does not affect browsers, but it matters for uptime monitors that use HEAD) |

## Source-control evidence

| Check | Result |
|---|---|
| `.git` in the project or parent folders | None found |
| Remote `srivishnu06/evidence-based-ai-image-forensics` | `main` = `1bd1517`; 3 commits; 264 files; clone 630 MB |
| Remote vs working copy | 262 identical · 2 differ (`.gitignore`, `api_server.py`) · 0 only on GitHub |
| Remote `api_server.py` vs the pre-M1 backup | Byte-identical |
| Working tree after `git init` + mixed reset | Identical size and mtime for every file |
| Secret-pattern scan of the full branch diff (`main..tracelens/dev`: AWS keys, GitHub tokens, private keys, password/secret/token assignments, email addresses) | No matches |
| Checkpoint / research-output changes in the branch | 0 files under `checkpoints/` or `outputs/` |
| Binary or generated files in the branch | None (22 files, about 1.3k lines of text) |
| Repository location | Moved: `srivishnu06/…` → **`srivishnumahendran/evidence-based-ai-image-forensics`** (GitHub redirect notice on push); `origin` updated. Public repository, default branch `main` |
| Push | `git push -u origin tracelens/dev` (normal push, no force), using the existing macOS keychain credential |
| Pull request | **Draft PR #1**: https://github.com/srivishnumahendran/evidence-based-ai-image-forensics/pull/1 (`tracelens/dev` → `main`; draft; not merged) |

---

# Milestone 3: deployment preparation (2026-12-07)

## AWS access

| Check | Result |
|---|---|
| AWS CLI (`aws`, `lightsailctl`) on the admin Mac | **Not installed** |
| `~/.aws` config/credentials; `AWS_*` environment variables | **None** |
| Account, existing Lightsail resources, Sydney bundle verified via API | **NOT RUN**: blocked by the missing authentication (see RUNBOOK §0) |
| Provisioning, deployment, public-URL tests, cloud measurements | **NOT RUN**: same blocker. No AWS resource has been created, and there is no public URL |

## Pricing, tax and currency inputs (public sources, checked 2026-12-07)

| Input | Value | Source |
|---|---|---|
| Lightsail Linux General Purpose $12 bundle | 2 GB RAM, 2 vCPU, 60 GB SSD, 3 TB listed transfer, 20% per-vCPU CPU baseline | aws.amazon.com/lightsail/pricing; Lightsail baseline-CPU docs |
| Sydney transfer | Sydney (with Mumbai, Jakarta, Malaysia, Hong Kong, São Paulo) plans "include half the data transfer allowances", so **1.5 TB** | Lightsail pricing page |
| GST | AWS Australia charges 10% GST to Australian accounts | aws.amazon.com/tax-help/australia |
| USD→AUD | 1.5225 (frankfurter.dev, 2026-12-04); 1.5190 (open.er-api, 2026-12-07) | |
| Estimate | US$12.00 + 10% GST = US$13.20 ≈ **A$20.1/month** (+ ≈A$0.6 if your card charges a ~3% FX fee) | within the A$50 limit |

## Trusted HTTPS on a bare IPv4 address

| Check | Result |
|---|---|
| Let's Encrypt profiles doc | IP identifiers are allowed **only** in `shortlived` (160 h ≈ 6 days); `classic`/`tlsserver` are DNS-only |
| Let's Encrypt production ACME directory (`/directory` meta.profiles) | Lists `classic`, `shortlived`, `tlsserver` |
| Let's Encrypt announcement 2026-01-15 | Six-day and IP-address certificates generally available; "IP address certificates must be short-lived certificates" |
| Caddy docs | The default for IP sites is the **internal (untrusted) CA**, so the issuer must be set explicitly. The `acme` issuer supports `profile` (experimental). Release notes: IP certificates (2.8.0), ACME profiles (2.10.0) |
| Production Caddyfile, `caddy validate` + `caddy adapt` with Caddy 2.11.9 | Valid. The IP subject's **only** issuer is `acme`, `ca=https://acme-v02.api.letsencrypt.org/directory`, `profile=shortlived`; `default_sni` set; HTTP/1.1 and HTTP/2; timeouts set |

### Empirical test: Caddy 2.11.9 against Pebble 2.10.3 (Let's Encrypt's ACME test server)

**What this proves and doesn't prove:** it checks the ACME *mechanics* of the pinned Caddy (IP identifier, profile, challenge, storage, renewal, SNI handling). Pebble is a test CA, so this does **not** show public trust. That can only be shown on the real deployment.

| Test | Result |
|---|---|
| Issue a certificate for IP `172.30.0.10` with `issuer acme { profile shortlived }` | PASS: TLS-ALPN-01 solved; SAN = `IP Address:172.30.0.10`; validity = the configured 240 s; curl strict verification against Pebble's root: `ssl_verify_result=0`, HTTP 200 |
| Restart Caddy (persistent `/data` volume) | PASS: "reloading managed certificate" from storage. It was inside its renewal window, so Caddy renewed via ARI and hot-swapped it; verification still 0 |
| Automatic renewal **without restart** (`renew_interval 20s`, 240 s certificates) | PASS: Caddy log shows renewals at 04:45:17 and 04:47:37 ("certificate renewed successfully" → "replaced certificate in cache"). Watcher: served serial changed 6F37…→B507… (04:50:06) → 40FE… (04:52:28), each before expiry; `verify=0 http=200` on all 12 probes over 3 min |
| Production topology: client connects to a **different** (private) address than the certificate's IP, **without SNI** (like browsers behind Lightsail NAT + Docker forwarding) | **Without `default_sni`: FAIL** (`tlsv1 alert internal error`, HTTP 000). **With `default_sni`: PASS** (HTTP 200, verify 0). `default_sni` was added to the production Caddyfile |
| Note | My first renewal watcher produced no data (`docker` was missing from its PATH). I fixed it and re-ran it; the results above come from the re-run plus Caddy's own log |

**Certbot** was not needed, because the pinned Caddy obtains and renews IP certificates natively.

## Public-demo guards (added in commit 612023b)

| Test (native uvicorn, Mac) | Result |
|---|---|
| 6 concurrent 19.4 MP uploads, `TRACELENS_MAX_PENDING_ANALYSES=2` | 4 × **429** in 27–32 ms ("server is busy…"); 2 × 200 (5.1 s, 9.5 s) |
| `/api/ready` during those decodes (decoding now off the event loop) | 200 in 1.5–10 ms |
| `TRACELENS_RATE_LIMIT_PER_MINUTE=3`, 4 sequential requests | 200, 200, 200, then **429** with `Retry-After: 60` |
| Server log | 0 tracebacks |

## Re-verification of the rebuilt image (commit 612023b)

Image `sha256:0d9f5772068ea4de5c20dff8401f0d1fbec0dac72029acd7b83e89c25ed28a81` (2,587,978,712 bytes), built from commit `612023b`.

| Check (`scripts/verify_docker.sh`) | Result |
|---|---|
| Cold start (warm-up off): `/api/ready` 503 `not_started` → first request | 1.51 s, then 1.27 s and 1.14 s |
| Normal start: liveness 7.9 s, ready 0.6 s later; Docker health | `healthy` |
| `verify_api.py` | **31/31**; warm median 1.12 s |
| Browser journey (served by the container: `com.docker.backend` on :8502; 4 POSTs in the container log) | **35/35** |
| Restart → liveness 8.2 s, ready 0.7 s later → `verify_api.py` | **31/31**; warm median 1.10 s |
| Memory: idle / highest `docker stats` sample (2.00 s interval) | 446 MiB / 556 MiB |

## Production-file rehearsal (unchanged `deploy/lightsail/compose.yaml` + `Caddyfile`)

Only these substitutions, through a scratch override file: CA = Pebble (`TRACELENS_ACME_CA`, trusted via `SSL_CERT_FILE`); "public IP" = a Compose-network address; host ports 127.0.0.1:8088/8443.

| Check | Result |
|---|---|
| Caddy obtained the IP certificate via the configured ACME directory | PASS |
| Mac → Docker port forwarding → Caddy, **no SNI**, strict verification against the issuing root | PASS (HTTP 200, verify 0) |
| `http://` → `308 https://<ip>/` | PASS |
| `verify_api.py` through Caddy (container client, strict TLS) | **31/31**; warm median 1.08 s |
| 4 concurrent 19.4 MP uploads | 2 × 429 (≤ 85 ms), 2 × 200 (3.2 s, 5.7 s) |
| 21 rapid requests from one client (20/min limit) | 20 × 415, then **429** |
| Another client during that window | 415 (not limited), so the limit is keyed on the real client IP via `X-Forwarded-For` |
| Rehearsal torn down (its project, volumes and tag only) | Done; other containers untouched |
