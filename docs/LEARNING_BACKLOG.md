# TraceLens — Learning Backlog

Concepts that came up while building TraceLens, recorded to study later rather than taught mid-task. Each entry says where it appears in this project. Mark an item `[x]` once you understand it.

## Hands-on evaluation task

- [x] **Robustness / evaluation experiment (2026-12-09).** Stage 1 clean baseline reproduced and 15-condition perturbation sensitivity measured; Stage 2 clean validation and test evaluation done ([RESEARCH_AUDIT.md](RESEARCH_AUDIT.md)). No model was retrained.
- [ ] **Outside this release's scope (optional future study):** Stage 2 perturbation testing, bootstrap confidence intervals, and any retraining.

## Python packaging and environments
- [ ] **Wheels and platform tags** (`macosx_10_9_x86_64`, `manylinux_2_28_x86_64`, `cp312`): why torch 2.8 installs on Linux but not on an Intel Mac. *Where:* `requirements-cpu-macos-intel.txt` vs `requirements-docker.txt`.
- [ ] **Local version labels and extra indexes** (`torch==2.8.0+cpu`, `--extra-index-url https://download.pytorch.org/whl/cpu`): how to get a CPU-only torch without about 3 GB of CUDA libraries.
- [ ] **Direct pins vs lockfiles vs constraints files** (`pip install -r reqs -c lock`), and cross-platform resolution with `pip install --dry-run --report --platform …`. *Where:* `requirements-docker.lock.txt`.
- [ ] **Import-time dependencies**: why `datasets` and `pyarrow` ship in an inference image (module-level imports), and lazy imports as a fix.

## PyTorch and ML engineering
- [ ] **`torch.load(weights_only=True)`**: why torch ≥ 2.6 changed the default (pickle can execute code), and how to check a checkpoint is safe.
- [ ] **`load_state_dict(strict=True)`** and what a key mismatch would tell you.
- [ ] **Floating-point non-determinism** across GPU/CPU, BLAS libraries and torch versions; choosing a regression tolerance relative to decision margins. *Where:* `docs/EVIDENCE.md`, "Baseline and tolerance".
- [ ] **Lossy re-encoding (JPEG/WebP) as distribution shift** for forensic detectors (image_17: 0.967 as PNG → 0.950 as JPEG → 0.924 as WebP).
- [ ] **Model warm-up**: why the first inference is slower (lazy loading, allocator and kernel initialisation) and how to move that cost to startup.

## Web backend (FastAPI)
- [ ] **Liveness vs readiness probes**: "process up" vs "able to serve correctly". *Where:* `/api/health` vs `/api/ready`.
- [ ] **FastAPI `lifespan`** startup/shutdown hooks and running work in a background thread.
- [ ] **`UploadFile`, multipart forms and HTTP status codes** 400/413/415/422/503.
- [ ] **`run_in_threadpool` and a global lock** around non-thread-safe model inference; what `--workers 1` means for memory and throughput.
- [ ] **Environment-variable feature flags** (`TRACELENS_ENABLE_VLM`, `TRACELENS_WARMUP`).

## Frontend
- [ ] **`npm ci` vs `npm install`**, and why copying `node_modules` between machines breaks `.bin` symlinks and native optional dependencies (esbuild, rollup).
- [ ] **Content-hashed asset filenames** (`index-DKXVvVDh.js`): why identical source gives an identical hash, and how this helps caching.
- [ ] **Surfacing server error details in the UI** instead of generic messages (the `vlm_error` bug).

## Testing
- [ ] **Black-box vs unit tests**: `tests/e2e/verify_api.py` tests the running server, while `pytest` tests functions.
- [ ] **Browser automation with Playwright**: locators, waiting for state, capturing console and network errors, screenshots.
- [ ] **Separating "expected" errors from real ones** in console and network logs.

## Containers
- [ ] **Multi-stage Docker builds**: separate build-time tools (Node, pip) from the runtime image.
- [ ] **`.dockerignore` allow-lists** and the build context (about 45 MB instead of the whole research folder).
- [ ] **Base-image pinning** (tags vs digests) and the trade-off with security patches.
- [ ] **Running as a non-root user** in containers.
- [ ] **Docker `HEALTHCHECK` and Compose healthchecks**: `start_period`, retries, and what "healthy" should mean.
- [ ] **Compose port binding** `127.0.0.1:8502:8502` vs `8502:8502`, and memory limits.
- [ ] **CPU architecture in images** (`linux/amd64` vs `linux/arm64`, e.g. AWS Graviton).
- [ ] **Measuring container memory**: sampled values (`docker stats`, about 2 s apart) vs the cgroup v2 high-water mark (`memory.peak`); anonymous memory vs page cache; why a sample is not a guaranteed peak.
- [ ] **CPU limits (`--cpus`)** and using them to predict latency on smaller cloud machines.
- [ ] **Shipping images without a registry** (`docker save | ssh docker load`) vs a registry (ECR/GHCR), and image tags tied to git commits.

## Git and source control
- [ ] **`git reset` modes** (`--soft` / mixed / `--hard`): why a mixed reset attached history without touching files.
- [ ] **Remote-tracking branches, feature branches and PRs** vs pushing to `main`.
- [ ] **Large binaries in Git**: plain blobs vs Git LFS vs release assets or S3; why moving existing files to LFS rewrites history.
- [ ] **`.gitignore` semantics**: why ignoring a path does not untrack files that are already committed, and how broad patterns (`README*`, `.env.*`) silently drop new files (use `git check-ignore -v`).
- [ ] **Repository renames and redirects** on GitHub, and updating `origin` with `git remote set-url`.
- [ ] **Draft pull requests** and the GitHub REST API; credential helpers (macOS keychain) and keeping tokens out of logs and process lists.

## Deployment (next milestones)
- [ ] **Burstable CPU (Lightsail baseline %, burst capacity)**: turning a per-request CPU cost into a sustainable request rate.
- [ ] **Swap as an OOM safety net** on small instances, and `vm.swappiness`.
- [ ] **Let's Encrypt HTTP-01 / TLS-ALPN-01 challenges** (why ports 80/443 stay open) and keeping Caddy's `/data` volume to avoid rate limits.
- [ ] **IP-address certificates**: ACME profiles (`shortlived`, about 6 days), why IP certificates must be short-lived, and ACME Renewal Information (ARI).
- [ ] **SNI and IP literals**: why browsers send no SNI for `https://1.2.3.4`, and why `default_sni` fixes handshakes behind NAT and port forwarding.
- [ ] **Testing ACME clients with Pebble** (Let's Encrypt's test CA) without touching production rate limits.
- [ ] **Load shedding**: in-flight caps vs rate limits, HTTP 429 + `Retry-After`, `X-Forwarded-For` trust boundaries.
- [ ] **Blocking the async event loop** with CPU-bound work (image decoding) and moving it to a thread pool.
- [ ] **Cloud CLI sign-in with temporary credentials** (`aws login`) vs long-lived access keys.
- [ ] **Estimating cloud cost**: list price → regional allowances → GST → currency conversion → card fees.
- [ ] **EC2 instance sizing** from measured memory and CPU; instance families (t3 vs c7i) and burst credits.
- [ ] **Reverse proxy with automatic TLS** (Caddy), and request body limits at the proxy.
- [ ] **Container registries** (ECR) and image tagging.
- [ ] **Cost estimation and teardown plans** before provisioning.

## Cloud operations (from the v1.1 deployment)
- [ ] **IAM least privilege:** managed vs customer policies, `aws:RequestedRegion` conditions, the IAM policy simulator, Access Analyzer validation, and why root should only do account tasks. *Where:* `deploy/lightsail/iam/`.
- [ ] **ACME Renewal Information (ARI)** and short-lived certificates: how the CA suggests a renewal window, and why a 6-day certificate needs monitoring that reaches a person. *Where:* RUNBOOK "Certificate renewal: production follow-up".
- [ ] **Burst-capable CPUs:** baseline vs burst credits on Lightsail, and why a one-off test doesn't measure sustained capacity.
- [ ] **Watchdog debouncing and maintenance windows:** why a health checker must not race manual operations. *Where:* `deploy/lightsail/healthwatch.sh`.

