# TraceLens — Build Status

**Last updated:** 2026-12-07 · **v1.1 deployed and publicly verified at <https://16.178.65.23/>** (Let's Encrypt certificate for the IP address; no domain).

| Area | Status |
|---|---|
| M1: native CPU inference on the Intel Mac | ✅ |
| M2: Docker image, browser + API verification, draft PR | ✅ [PR #1](https://github.com/srivishnumahendran/evidence-based-ai-image-forensics/pull/1) (draft, not merged) |
| M3: public-demo guards, IP certificate configuration, production Compose rehearsal | ✅ |
| M4: v1.1: `server/` package, new UI, request-state fixes, accessibility, smaller image, CI, watchdog | ✅ verified locally (pytest 36, API 31/31, browser 51/51, request behaviour 11/11, axe 0 violations) |
| M4: Lightsail provisioning (Sydney) | ✅ `tracelens-1` + static IP `16.178.65.23` |
| M4: public verification with normal certificate validation | ✅ `tests/e2e/verify_public.sh 16.178.65.23` → ALL PASSED (2026-12-07 17:20 AEDT) |

Details: [EVIDENCE.md](EVIDENCE.md) · Operations, rollback, teardown: [deploy/lightsail/RUNBOOK.md](../deploy/lightsail/RUNBOOK.md) · Study list: [LEARNING_BACKLOG.md](LEARNING_BACKLOG.md)

---

## What is deployed (provenance)

| Item | Value |
|---|---|
| Public URL | `https://16.178.65.23/` (HTTP redirects with 308) |
| Source revision of the image | `28a5744b7923769333af5de91dc892be68b4382d` (branch `tracelens/dev`). Later commits change no image input; `ship-image.sh` checks this with `git diff` |
| Image | `tracelens:28a5744b7923`, ID `sha256:4eb2b214572d1c27563069b182f121b8cabf900b6b217852c9744d95f3485fde`, 1.70 GiB, OCI label `org.opencontainers.image.revision` = the commit above |
| Release archive | `outputs/api/release/tracelens-28a5744b7923.tar.gz` (not in Git), 421,017,886 bytes, SHA-256 `55e524801a140e70086cd08420301b7b53a53b7599590f7e490eda807747ad0c`. Checked on the Mac and on the instance; the loaded image ID matched |
| Local verification of that image | `outputs/api/docker_verify_20261207_171518` |
| Public verification | `outputs/api/public_verify_20261207_172046` |
| Checkpoints | `deit_tiny_detector.pt` (SHA-256 `40a30bf1…`), `deit_region_calibrated.pt` (`e34135ce…`), unchanged; thresholds unchanged |
| Proxy | `caddy:2.11.9-alpine`, Let's Encrypt production, `shortlived` profile |

## AWS resources (account ****8125, ap-southeast-2)

| Resource | Name / ID | Notes |
|---|---|---|
| Instance | `tracelens-1` (`i-0dc63fb2cc7543084`), bundle `small_3_2`, Ubuntu 24.04, ap-southeast-2a | Created 2026-12-07 17:15 AEDT. 2 GB, 2 vCPU, 60 GB, 1,536 GB transfer (API-verified) |
| Static IP | `tracelens-ip` = `16.178.65.23` | Free while attached |
| SSH key pair | `tracelens-admin` (fingerprint `fa:11:c3:b7:…:07:c3`) | Private key only at `~/.ssh/tracelens-lightsail` on the admin Mac; not in Git |
| Firewall | 80/443 from anywhere (IPv4 + IPv6); 22 from the admin IP/32 + `lightsail-connect` | |

Nothing else was created: no ECR, database, load balancer, snapshot, domain, alarm or access key. Before creation there were no Lightsail resources in any enabled region.

## Cost (A$50/month limit)

US$12.00 + 10% GST = US$13.20 ≈ **A$20.1/month** at 1.52 AUD/USD, plus ≈ A$0.6 if the card charges a ~3% foreign-transaction fee. **Expected ≈ A$20–21/month.** Assumptions and sources: RUNBOOK "Cost estimate".

## Known issues and limits

1. **AWS access was done as the root user** (temporary `aws login` credentials; no access keys created). Create an IAM identity with Lightsail-only permissions for future operations.
2. The IP certificate lasts ~6 days and covers **IPv4 only**. The instance is also reachable on IPv6, where browsers would get a name-mismatch error; nobody is pointed at the IPv6 address.
3. The watchdog restarted both containers once during the deliberate `docker compose restart` test (a race with the manual restart, logged as `RECOVER`). Fixed afterwards: restarts now need the failure to persist for 60 s, and a `.maintenance` flag pauses the watchdog during manual operations (14/14 scenario tests). The fixed script is installed on the instance.
4. Cloud latency (warm median 2.0–2.3 s per analysis) was measured with almost no CPU burst credit on a new instance. Sustained throughput has **not** been measured; a single worker processes one analysis at a time.
5. Automatic certificate renewal has been tested only against Let's Encrypt's test server (Pebble). The first production renewal must happen before the current certificate expires on 2026-12-13 21:21 UTC (Caddy normally renews with about 2 days left); check `journalctl -t tracelens-healthwatch` (`cert_hours_left`) after that date.
6. No licence file has been chosen for the repository.

## Next concrete step

Review and, if happy, merge PR #1 yourself. The suggested squash-merge message is in the PR description.
