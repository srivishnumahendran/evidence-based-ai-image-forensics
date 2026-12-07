# TraceLens — Build Status

**Last updated:** 2026-12-07 · **Milestone 2 complete** · **Next:** Milestone 3, the first Lightsail deployment (needs your approval to create paid resources)

| Area | Status |
|---|---|
| M1: image → backend → model → result (native Intel Mac, CPU) | ✅ |
| Browser journey, native server | ✅ 35/35 |
| Browser journey, **container** | ✅ 35/35 |
| Container API, readiness, regression and invalid-input checks | ✅ 31/31, and 31/31 again after restart |
| Production stack (Caddy + app) tested locally | ✅ 31/31 API, 35/35 browser |
| Git baseline → pushed branch → **draft PR** | ✅ https://github.com/srivishnumahendran/evidence-based-ai-image-forensics/pull/1 |
| Lightsail deployment files + cost estimate | ✅ Prepared; **nothing provisioned** |

Raw numbers: [EVIDENCE.md](EVIDENCE.md) · Deployment runbook: [deploy/lightsail/RUNBOOK.md](../deploy/lightsail/RUNBOOK.md) · Study list: [LEARNING_BACKLOG.md](LEARNING_BACKLOG.md)

---

## Launch commands

### Docker Compose (recommended; currently running)

```bash
cd ~/Projects/ai_image_forensics_improved
export PATH="/Applications/Docker.app/Contents/Resources/bin:$PATH"   # Docker Desktop's CLI is not on PATH by default
docker compose up --build -d          # build if needed + start
docker compose ps                     # "(healthy)" = models loaded and an inference succeeded
open http://127.0.0.1:8502/
docker compose logs -f tracelens
docker compose down                   # stop
bash scripts/verify_docker.sh         # full re-verification → outputs/api/docker_verify_<ts>/
```

### Native (development)

```bash
docker compose down                    # free port 8502 first
TRACELENS_WARMUP=1 .venv/bin/python -m uvicorn api_server:app --host 127.0.0.1 --port 8502 --workers 1
```

| URL | Meaning |
|---|---|
| http://127.0.0.1:8502/ | Dashboard |
| http://127.0.0.1:8502/api/health | **Liveness** only (the process answers HTTP) |
| http://127.0.0.1:8502/api/ready | **Readiness**: 200 only after the checkpoints are loaded **and** an inference has succeeded, otherwise 503 with `state` |

Settings: `TRACELENS_ENABLE_VLM` (default `0`), `TRACELENS_WARMUP` (`1` in Docker; `0` natively).

---

## Milestone 2 results (summary; details in EVIDENCE.md)

| Check | Native Mac | Docker container |
|---|---|---|
| Browser journey (preview, loading, result, 3 evidence views, compare, report, VLM-disabled message, 4 invalid uploads, console/network) | ✅ 35/35 | ✅ 35/35, served by `com.docker.backend`; the native server was stopped; the container logged exactly the journey's 4 analyze POSTs |
| API checks: liveness, readiness, assets, 2 real images, VLM requested, 6 invalid inputs | ✅ 31/31 | ✅ 31/31 |
| Restart → ready again → full re-check | n/a | ✅ 31/31 (liveness 8.8 s, ready 0.9 s later) |
| Regression vs SageMaker GPU baseline (verdict, category and regions exact; scores within 1e-3) | ✅ max \|Δ\| 7.7e-7 | ✅ max \|Δ\| 2.4e-7 |
| Readiness 503 → 200 transition | ✅ | ✅ (`not_started` / `warming_up` → `ready`) |
| `pytest` | ✅ 17 passed | **Not run** (pytest is not in the runtime image) |
| Lint | ✅ | n/a |

**Fixes made during the milestone:**
1. VLM card showed the wrong reason (found by the browser test; `App.tsx`).
2. `verify_docker.sh` claimed a 0.5 s memory-sampling interval that `docker stats` cannot achieve. It now measures and reports the real interval, and gained cold-start, serving-process and restart checks.
3. `deploy/lightsail/README.md` was silently git-ignored by the repo's `README*` rule, so it was renamed to `RUNBOOK.md`.
4. `.env.example` would have been ignored by `.env.*`, so it was renamed to `env.example`.

The Docker image built successfully on the first attempt. No runtime failures occurred.

### Measurements (container on Docker Desktop, Intel Mac; Docker VM with 12 CPUs and 7.75 GiB)

| Metric | Value |
|---|---|
| Image size | **2.41 GiB** unpacked (venv 1.81 GB, of which torch is 718 MB); **589 MB** gzip for transfer |
| First build | 303 s |
| Liveness after `up` | 8.0–8.8 s; ready 0.6–0.9 s later with warm-up |
| **Cold first request** (warm-up off, includes model load) | **1.96 s** |
| **Warm requests** | median **1.12 s** (1.03–1.27 s); 1.21–1.25 s after restart |
| Limited to 2 CPUs / 1 CPU | 1.60–1.96 s / 2.37–3.18 s per request |
| Memory, idle | 436–445 MiB |
| Memory during normal checks | highest `docker stats` sample 560 MiB at a **measured 2.01 s interval**; kernel high-water mark (`memory.peak`) 593 MiB |
| Memory, worst case (4 concurrent 19.4 MP uploads) | highest **0.11 s-interval** sample 1036 MiB; kernel `memory.peak` **1146 MiB** (includes page cache) |
| Response size per analysis | 3.71 MB (gzip saves only 1.3%) + 1.28 MB upload |

These are observed samples and high-water marks from this run, not guaranteed peaks.

---

## Source control

- Local `main` = `origin/main` = `1bd1517` (unchanged). Work is on **`tracelens/dev`** (6 commits), pushed normally with no force-push.
- **The repository moved:** GitHub now serves it at `srivishnumahendran/evidence-based-ai-image-forensics` (the old `srivishnu06/…` URL redirects). `origin` has been updated. The repository is **public**, so the pushed branch is publicly visible.
- **Draft PR #1:** https://github.com/srivishnumahendran/evidence-based-ai-image-forensics/pull/1, `tracelens/dev` → `main` (the actual default branch). Not merged.
- Checks before pushing:
  - A secret-pattern scan of the whole branch diff found nothing.
  - No email addresses were added.
  - 0 files under `checkpoints/` or `outputs/` changed.
  - The branch contains no binary or generated files.
- Still kept local and git-ignored: `report_archive/`, zips, `.bak`/`.before_*` backups, `.venv`, `node_modules`, `frontend/dist`, `outputs/api/` (verification evidence).
- Large files: the repo already stores 17 checkpoints (about 380 MB) as normal Git blobs. Add no more. Moving them to LFS would rewrite published history, so that is your decision, and it is not needed now.

---

## Deployment preparation: Lightsail (prepared, not provisioned)

- **Target:** one Lightsail Linux instance running Docker Compose, with **Caddy** (Let's Encrypt TLS, 25 MB body cap, security headers) in front of the unified TraceLens image. The app port is not exposed. Files are in `deploy/lightsail/`.
- **Image delivery:** the exact verified image is shipped with `docker save | ssh docker load` (`ship-image.sh`; it refuses to run if image inputs have uncommitted changes). **No ECR is needed**, because both the Mac build and the Lightsail instance are x86_64, and rebuilding torch on a 2 GB instance would be slow and could hit memory limits.
- **Plan:** **$12/month General Purpose (2 GB RAM, 2 vCPU, 20% baseline, 60 GB SSD, 3 TB transfer).**
  - The $7 plan (1 GB) is rejected: the measured worst case is 1.15 GiB, before the OS and Docker.
  - The app container is limited to 1536 MiB, with a 2 GiB swap file as a safety net.
  - The $24 plan (4 GB) is the upgrade path.
- **Cost estimate:** **about $12/month** (about $0.40/day). The static IP is free while attached. Transfer below 3 TB (about 600k analyses) is included. Optional snapshots cost $0.05/GB-month. The free tier is not counted.
- **CPU budget (derived, not measured on Lightsail):** at least about 400 analyses per hour within the baseline. Throttled, an analysis would take roughly 9 s.

---

## Remaining blockers and known issues

1. **Deployment needs your inputs and approval:** an AWS account with Lightsail access, a domain or subdomain for HTTPS, and a go-ahead to create the $12/month instance. Nothing in Milestone 3 can proceed without these.
2. **Lightsail latency is unmeasured.** Its CPU differs from this Mac. Measure after deploying with `verify_api.py` against the HTTPS URL.
3. **Image size (2.41 GiB):** `datasets`/`pyarrow`/`pandas`/`scipy` and `qwen-vl-utils` are pulled in only by module-level imports. Making those imports lazy would cut several hundred MB. This is an optimisation, not a blocker.
4. `HEAD /` returns 405 (this was already the case). Use `GET /api/ready` for any uptime monitor.
5. `pytest` is not run in the container. The black-box regression covers the inference path.
6. The lockfile is x86_64 only. That's fine for Lightsail, but ARM hosts would need a second lock.

---

## Next concrete deployment step

**Approve Milestone 3 and send me:**
1. Confirmation to create **one $12/month Lightsail instance** in Sydney.
2. The **domain or subdomain** to use (for example `tracelens.<your-domain>`) and confirmation that you can add an `A` record.

Then follow `deploy/lightsail/RUNBOOK.md`:
1. Create the instance with `setup-instance.sh` as its launch script.
2. Attach a static IP and set the firewall (80/443, and SSH from your IP only).
3. Add the DNS `A` record.
4. Run `ship-image.sh`.
5. Run `verify_api.py` and the browser journey against the HTTPS URL.

Teardown steps are in the runbook.

---

## History

- **Milestone 1:** Intel-Mac CPU environment (`requirements-cpu-macos-intel.txt`, torch 2.2.2, since there are no x86_64 macOS wheels after 2.2.2); `TRACELENS_ENABLE_VLM` switch; broken copied `node_modules` regenerated with `npm ci`. Checkpoints are real binaries and load with `strict=True` and `weights_only=True`.
- **Milestone 2:** browser journey, readiness endpoint, Git baseline, multi-stage Dockerfile and Compose, pinned Linux lock, container verification, Lightsail deployment preparation, draft PR #1.
