# TraceLens — Build Status

**Last updated:** 2026-12-07 · **Milestone 3 (AWS deployment): prepared and rehearsed. BLOCKED on AWS sign-in, not deployed.**

| Area | Status |
|---|---|
| M1: native CPU inference on the Intel Mac | ✅ |
| M2: Docker image, browser + API verification, draft PR | ✅ [PR #1](https://github.com/srivishnumahendran/evidence-based-ai-image-forensics/pull/1) (draft, not merged) |
| M3: public-demo hardening (in-flight cap, rate limit, off-loop decoding, connection limits) | ✅ Implemented and verified locally |
| M3: trusted HTTPS on a bare IP (Let's Encrypt `shortlived` via Caddy 2.11.9) | ✅ Configured; mechanics verified against Pebble (issuance, restart, renewal, no-SNI NAT path). **Public trust not yet verified** |
| M3: rebuilt image re-verified in Docker | ✅ 31/31 API (before and after restart), 35/35 browser |
| M3: production Compose + Caddyfile rehearsal | ✅ 31/31 API, guards, per-client limit |
| M3: AWS account check, Lightsail provisioning, public deployment, cloud tests and measurements | ⛔ **NOT RUN**: no AWS CLI or credentials on this Mac |
| Public URL | **None yet** |

Details: [EVIDENCE.md](EVIDENCE.md) · Deployment and operations: [deploy/lightsail/RUNBOOK.md](../deploy/lightsail/RUNBOOK.md) · Study list: [LEARNING_BACKLOG.md](LEARNING_BACKLOG.md)

---

## The blocker and the exact steps to clear it

1. Install AWS CLI v2 (official installer; supports Intel Macs):
   ```bash
   curl -fsSL "https://awscli.amazonaws.com/AWSCLIV2.pkg" -o /tmp/AWSCLIV2.pkg
   sudo installer -pkg /tmp/AWSCLIV2.pkg -target /
   ```
2. Sign in with temporary console credentials (CLI ≥ 2.32): `aws login --region ap-southeast-2`, then `aws sts get-caller-identity`.
   Use an IAM identity with Lightsail permissions plus `SignInLocalDevelopmentAccess` (the root user works but isn't recommended).
3. Tell me it's done. I'll run `bash deploy/lightsail/provision.sh` (plan only), show you the inventory, then `--apply`, `ship-image.sh` and `verify_public.sh`.

---

## Launch commands

**Local (Docker, currently running):**

```bash
cd ~/Projects/ai_image_forensics_improved
export PATH="/Applications/Docker.app/Contents/Resources/bin:$PATH"
docker compose up --build -d && docker compose ps      # "(healthy)" = models loaded and inference succeeded
open http://127.0.0.1:8502/
bash scripts/verify_docker.sh                           # full local verification
```

**AWS (after sign-in), from the project root:**

```bash
bash deploy/lightsail/provision.sh            # inventory + plan (no changes)
bash deploy/lightsail/provision.sh --apply    # create/reuse tracelens-1 + tracelens-ip + key + firewall (PAID)
bash deploy/lightsail/ship-image.sh <IP>      # exact verified image → Compose (Caddy + app) → watchdog cron
bash tests/e2e/verify_public.sh <IP>          # public tests; TLS validation never disabled
```

Public URL once deployed: `https://<static-ip>/`

---

## Provenance (what will be deployed)

| Item | Value |
|---|---|
| Git commit of the image inputs | `612023b` (branch `tracelens/dev`; later commits change docs only) |
| Image | `tracelens:local`, ID `sha256:0d9f5772068ea4de5c20dff8401f0d1fbec0dac72029acd7b83e89c25ed28a81`, 2.41 GiB |
| Tag on the server | `tracelens:<12-char commit>`. `ship-image.sh` refuses uncommitted image inputs and checks the remote image ID equals the local one |
| Checkpoints in the image | `deit_tiny_detector.pt` (SHA-256 `40a30bf1…`), `deit_region_calibrated.pt` (`e34135ce…`), unchanged |
| Proxy | `caddy:2.11.9-alpine` |

---

## Milestone 3 changes

| File | Change |
|---|---|
| `api_server.py` | `TRACELENS_MAX_PENDING_ANALYSES` (default 2: running + queued; extras get 429 + `Retry-After`); `TRACELENS_RATE_LIMIT_PER_MINUTE` (per client IP, default off locally, 20 in the deployment); image decoding moved off the event loop (readiness stays responsive during large uploads); 4xx errors no longer risk being turned into 500s. Backup: `report_archive/api_backups/api_server.before_tracelens_m3.py` |
| `Dockerfile` | uvicorn `--limit-concurrency 32 --timeout-keep-alive 5` |
| `deploy/lightsail/Caddyfile` | Explicit Let's Encrypt issuer with `profile shortlived` (IP certificate); **`default_sni`** (without it, SNI-less IP clients behind NAT fail; reproduced); read/write/idle timeouts; HTTP/1.1 and HTTP/2 only |
| `deploy/lightsail/compose.yaml`, `env.example` | Guard settings; `FORWARDED_ALLOW_IPS` (the app port isn't published, so only Caddy can set the header); `TRACELENS_ACME_CA` (production default, staging for rehearsal) |
| `deploy/lightsail/provision.sh` (new) | Idempotent AWS CLI provisioning: inventory first, reuses `tracelens-*` resources, picks the bundle by requirements (US$12, 2 GB, 2 vCPU, IPv4), local RSA key (Lightsail imports `ssh-rsa` only), firewall 80/443 public and 22 from the admin IP + Lightsail browser SSH |
| `deploy/lightsail/healthwatch.sh` (new) | Cron watchdog every 5 min: public HTTPS readiness with full verification, certificate hours left, restart if unhealthy, disk, memory, load. Writes to the journal |
| `deploy/lightsail/ship-image.sh` | Takes the IP; skips transfer if the image is present; checks the image ID; writes `.env`; installs the cron job |
| `tests/e2e/verify_public.sh` (new) | Public verification: 3 independent trust stores, redirect, closed app port, API, browser, guards, restart, certificate persistence, server snapshots |
| `deploy/lightsail/RUNBOOK.md` | Rewritten: Sydney 1.5 TB transfer, AUD cost with GST, certificate procedure, operations, teardown; removed unmeasured throughput and capacity claims |

---

## Cost estimate (A$50/month limit)

US$12.00 (Lightsail $12 bundle, Sydney: 2 GB, 2 vCPU, 60 GB, **1.5 TB** transfer, IPv4 included) + 10% GST = US$13.20, which is **≈ A$20.1/month** at 1.52 AUD/USD. Add ≈ A$0.6 if your card charges a ~3% foreign-transaction fee. The static IP (while attached) and the Let's Encrypt certificate cost nothing. **Expected ≈ A$20–21/month, about A$29 under the limit.** There's no budget gap. Details and sources: RUNBOOK.

---

## Remaining blockers and known issues

1. ⛔ **No AWS CLI or sign-in.** Everything AWS-side (account check, inventory, provisioning, public tests, cloud latency, memory and burst measurements) is **not run**.
2. **Public certificate trust is unproven until deployment.** Pebble proves the mechanics, not browser trust. Let's Encrypt production issuance for this IP is the first live check.
3. **Cloud performance is unknown.** No Lightsail latency or capacity figure is claimed; it will be measured.
4. Image size (2.41 GiB; lazy imports would shrink it), `HEAD /` returns 405, and pytest isn't run in the container. All of these are unchanged from M2.

## Next concrete step

Complete the three steps in "The blocker" above (install the AWS CLI, run `aws login --region ap-southeast-2`, then tell me). I'll then run the inventory and plan, and only create the resources if the account has no conflicting `tracelens-*` resources and the plan matches this estimate.
