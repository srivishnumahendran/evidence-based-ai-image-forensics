# TraceLens on Amazon Lightsail: runbook and cost estimate

**Status: prepared, not provisioned.** No AWS resources have been created. Every number below is either measured locally (see `docs/EVIDENCE.md`) or quoted from AWS pages on 2026-12-07. Each one is labelled with its source.

## Architecture

```
Internet ──443/80──▶ Lightsail instance (Ubuntu 24.04, Docker Compose)
                      ├─ caddy:2.11.9-alpine   TLS (Let's Encrypt), 25 MB body cap, security headers
                      └─ tracelens:<git-sha>   React build + FastAPI + 2 CPU checkpoints (port 8502, internal only)
```

The frontend and backend stay together in one image, as agreed. The instance **never builds**: it runs the exact image that passed `scripts/verify_docker.sh`, shipped over SSH with `docker save | docker load`. There is no ECR and no registry, because the image is built on an x86_64 Mac and Lightsail instances are x86_64.

## Sizing from measurements

| Requirement | Measured locally (Docker, linux/amd64) | Implication |
|---|---|---|
| Memory, idle after warm-up | 436–445 MiB | |
| Memory, normal checks | highest `docker stats` sample 560 MiB (2 s interval); kernel `memory.peak` 593 MiB | |
| Memory, worst case: 4 concurrent ~19.4 MP uploads | kernel `memory.peak` **1146 MiB** (includes page cache); highest 0.11 s sample 1036 MiB (anon 1023 MiB) | The 1 GB plan is too small. **2 GB fits** with a 1536 MiB container limit and 2 GiB swap |
| Latency limited to 2 CPUs | 1.60–1.96 s per analysis | On the 2 vCPU plan, expect about 2 s (the Lightsail CPU may differ from this Mac) |
| Latency limited to 1 CPU | 2.37–3.18 s | |
| Image size (compressed transfer) | 2.41 GiB unpacked; 589 MB `docker save \| gzip -1` | One-time upload per release |
| Traffic per analysis | 1.28 MB upload + 3.71 MB response (gzip saves only 1.3%: the payload is already-compressed PNG in base64) | About 5 MB per analysis, counted both ways against the allowance |

**CPU budget (derived, not measured on Lightsail):**
- One analysis keeps at most 2 vCPUs busy for about 1.8 s, which is ≤ 3.6 vCPU-seconds.
- The $12 plan's baseline is 20% per vCPU × 2 vCPUs = 0.4 vCPU-s per second = 1,440 vCPU-s per hour.
- That sustains roughly **≥ 400 analyses per hour** without spending burst credits, which is far above portfolio-demo traffic.
- If the credits ever run out, the instance is throttled to baseline, and an analysis would take roughly 9 s (estimated).

## Plan choice: Lightsail Linux, General Purpose, dual-stack

| Plan (AWS pricing page, 2026-12-07) | RAM / vCPU / SSD / transfer | CPU baseline | Verdict |
|---|---|---|---|
| $7/mo | 1 GB / 2 / 40 GB / 2 TB | 10% | ✗ Worst case is 1.15 GiB plus OS and Docker |
| **$12/mo** | **2 GB / 2 / 60 GB / 3 TB** | **20%** | ✓ **Start here** |
| $24/mo | 4 GB / 2 / 80 GB / 4 TB | 20% | Upgrade path (via snapshot) if swap or OOM shows up; the CPU is the same |

IPv6-only plans are $2 cheaper, but IPv4-only visitors could not reach them, so they're not used.

## Cost estimate

| Item | Monthly | Source |
|---|---|---|
| Instance, $12 plan (includes public IPv4, 60 GB SSD, 3 TB transfer) | **$12.00** (about $0.40/day; billed hourly up to the monthly price) | AWS Lightsail pricing page |
| Static IP | $0 while attached to an instance (*release it after deleting the instance*) | Included in all plans per the pricing page |
| Data transfer | $0 below 3 TB, which is about 600k analyses at about 5 MB each | Measured response size + plan allowance |
| Snapshots (optional) | $0.05 per GB-month, so at most about $3 for a 60 GB snapshot | Pricing page |
| TLS certificate | $0 (Let's Encrypt via Caddy) | |
| Domain | $0 if you already own one; otherwise the registrar's price | |
| **Expected total** | **about $12/month**, or about $3 for a one-week trial | |

The pricing page says new accounts can "get started with Amazon Lightsail for free", but the specific free-tier terms aren't confirmed here, so they are **not** counted.

## Runbook (do not run until approved)

Prerequisites: an AWS account with Lightsail access, and a domain or subdomain you control (needed for HTTPS).

1. **Create the instance** in the Lightsail console:
   - Region: Sydney (ap-southeast-2), the same region as the original SageMaker work.
   - Platform: Linux/Unix. Blueprint: OS only, Ubuntu 24.04 LTS. Plan: $12 dual-stack.
   - Under "Add launch script", paste `deploy/lightsail/setup-instance.sh`. Name: `tracelens-1`.
2. **Attach a static IP**: Networking → Create static IP → attach it to `tracelens-1`.
3. **Set the firewall** (instance → Networking → IPv4):
   - Keep HTTP 80, which is needed for Let's Encrypt and the redirect.
   - Add HTTPS 443.
   - Restrict SSH 22 to your own IP.
   - Do the same for IPv6.
4. **Point DNS** at the static IP: add an `A` record such as `tracelens.<your-domain>`.
5. **Download the SSH key** (Account → SSH keys, for this region), then run `chmod 600 ~/.ssh/lightsail-syd.pem`.
6. **Wait for setup to finish:** `ssh -i ~/.ssh/lightsail-syd.pem ubuntu@<IP> 'cloud-init status --wait && docker compose version'`
7. **Ship and start**, from the project root on the Mac:
   ```bash
   bash deploy/lightsail/ship-image.sh ubuntu@<IP> ~/.ssh/lightsail-syd.pem
   ssh -i ~/.ssh/lightsail-syd.pem ubuntu@<IP>
   nano /opt/tracelens/.env            # TRACELENS_SITE_ADDRESS=tracelens.<your-domain>
   cd /opt/tracelens && docker compose up -d && docker compose ps
   ```
8. **Verify** from the Mac:
   ```bash
   python3 tests/e2e/verify_api.py https://tracelens.<your-domain>
   node tests/e2e/dashboard_journey.mjs https://tracelens.<your-domain>/ outputs/vlm/step78_live_crops/image_17_original.png outputs/api/lightsail_browser
   ```
9. **Watch** the Lightsail metrics for "CPU burst capacity". On the instance, run `docker compose logs -f` and `free -m`.

**Release a new version:**
1. Commit, then run `docker compose build` and `bash scripts/verify_docker.sh` locally.
2. Run `ship-image.sh` again.
3. On the instance, run `docker compose up -d`.

**Roll back:** older tags stay loaded on the instance. Set `TRACELENS_TAG=<old sha>` in `.env`, then run `docker compose up -d`.

## Teardown (stop all charges)

1. Lightsail console → delete the instance `tracelens-1`.
2. Networking → **release the static IP**, because unattached static IPs are not free.
3. Delete any snapshots.
4. Remove the DNS `A` record.

## Known limits of this setup

- Single instance, single worker: no redundancy, and requests are processed one at a time (by the model lock).
- Uploaded images are processed in memory and not stored. Caddy access logs record IPs and paths; they are rotated at 10 MB × 3 files.
- The research-prototype disclaimers in the UI still apply. This is not a forensic certification service.
