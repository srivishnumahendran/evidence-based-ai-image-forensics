# TraceLens on Amazon Lightsail: runbook

**Status (2026-12-07): prepared and rehearsed locally; NOT provisioned.** Provisioning is blocked because there is no AWS CLI or sign-in on the admin Mac (see "0. Prerequisites"). No AWS resources exist yet, and no public URL exists yet.

## Architecture

```
Browser ──HTTPS 443 / HTTP 80──▶ Lightsail static IPv4 ──▶ instance tracelens-1 (Ubuntu 24.04, Docker Compose)
                                                         ├─ caddy:2.11.9-alpine   Let's Encrypt IP certificate (shortlived),
                                                         │                         25 MB body cap, timeouts, security headers
                                                         └─ tracelens:<git-sha>    React + FastAPI + 2 CPU checkpoints
                                                                                   (port 8502: Compose network only)
```

The frontend and backend are in one image. The instance never builds: `ship-image.sh` sends the exact image that passed `scripts/verify_docker.sh`, and checks that the image ID is identical on both ends. There is no registry (ECR is not needed, because the Mac build and Lightsail are both x86_64).

| Item | Value |
|---|---|
| Region / AZ | ap-southeast-2 (Sydney) / ap-southeast-2a |
| Instance | `tracelens-1`, Linux/Unix, Ubuntu 24.04 LTS, bundle chosen by `provision.sh` (US$12, 2 GB, 2 vCPU, public IPv4) |
| Static IP | `tracelens-ip` |
| SSH key | `tracelens-admin` (RSA-4096, generated locally at `~/.ssh/tracelens-lightsail`; only the public key is uploaded) |
| Firewall | TCP 80 and 443 open to everyone (IPv4 and IPv6); TCP 22 only from the admin's current IP/32 plus Lightsail browser SSH (`lightsail-connect`); nothing else |
| Public URL | `https://<static-ip>/` (filled in after provisioning) |

## HTTPS on a bare IP address (no domain)

- **Let's Encrypt** issues IP-address certificates only under the **`shortlived` profile**, which gives about 6 days of validity. This has been generally available since 2026-01-15. The production ACME directory advertises `shortlived` (checked 2026-12-07).
- **Caddy's default** for an IP site is its *internal, untrusted* CA. That's why the Caddyfile sets `tls { issuer acme { dir {$TRACELENS_ACME_CA}; profile shortlived } }` explicitly. `caddy adapt` confirms the IP's only issuer is Let's Encrypt production with `profile: shortlived`.
- **`default_sni` is required.** Browsers send no SNI for IP URLs, and behind Lightsail NAT plus Docker port forwarding, Caddy only sees its container address. A local reproduction showed that without `default_sni` every handshake fails (`tlsv1 alert internal error`), and with it they succeed.
- **Renewal** is automatic and handled by Caddy (ACME Renewal Information plus Caddy's own lifetime checks). Renewed certificates are hot-swapped without a restart. No cron job or Certbot is needed. This was tested with Caddy 2.11.9 and Pebble on 240 s certificates: it renewed every ~2.3 min, the served serial changed, and strict verification passed throughout.
- **Persistence:** certificates and the ACME account live in the `caddy_data` volume. A restart reloads them instead of re-issuing. **Never run `docker compose down -v`** on the server: it deletes certificates and risks Let's Encrypt rate limits.
- **Watchdog:** `healthwatch.sh` (cron, every 5 min) logs the hours left on the certificate and warns below 24 h. Caddy normally renews with about 2 days left, so the warning means renewal is failing.
- **Not used:** self-signed or staging certificates, or browser-warning bypasses. To rehearse issuance against Let's Encrypt **staging** first, set `TRACELENS_ACME_CA=https://acme-staging-v02.api.letsencrypt.org/directory` in `.env`. A staging certificate is **not** a successful deployment, so switch back to production and verify trust afterwards.

### Certificate renewal procedure

| Situation | Action |
|---|---|
| Normal | Nothing to do. Check with `journalctl -t tracelens-healthwatch -n 5` (`cert_hours_left`) and `docker compose logs caddy \| grep -i certif` |
| `cert_hours_left` < 24 or a renewal error in the Caddy log | `docker compose logs caddy` → check that port 80/443 are open in the Lightsail firewall and that the static IP is still attached → `docker compose restart caddy`, which retries immediately using the stored account |
| Certificate expired | Same as above. While it's expired, browsers will show an error: do not tell users to bypass it |
| Static IP changed (new IP) | Update `TRACELENS_SITE_ADDRESS` in `.env`, then run `docker compose up -d`. Caddy obtains a certificate for the new IP |

## Measured requirements (local Docker on an Intel Mac, not yet on Lightsail)

| Metric | Value (see docs/EVIDENCE.md) |
|---|---|
| Container memory, idle | ~0.44 GiB |
| Container memory, 4 concurrent ~19 MP uploads (before the in-flight cap existed) | kernel `memory.peak` 1146 MiB |
| Image | 2.41 GiB unpacked; 589 MB compressed transfer |
| Traffic per analysis | about 1.3 MB upload + 3.7 MB response |
| Latency with `--cpus 2` / `--cpus 1` on the Mac | 1.6–2.0 s / 2.4–3.2 s |

**Lightsail CPU, latency, memory and burst behaviour have not been measured yet.** Its CPUs differ from this Mac, and the 2 vCPU plan has a 20% per-vCPU baseline with burst credits. `verify_public.sh` and the measurement step below will record the real figures. No throughput or capacity figure is claimed before then.

**Plan choice:** $12 (2 GB). The measured worst case (1.15 GiB) doesn't fit the $7 plan (1 GB) alongside the OS and Docker. The app container is limited to 1536 MiB, and `setup-instance.sh` adds 2 GiB of swap. The upgrade path is the $24 plan (4 GB), via snapshot.

## Cost estimate (budget: A$50/month total)

| Item | USD/month | Notes |
|---|---|---|
| Lightsail Linux $12 bundle (2 GB, 2 vCPU, 60 GB SSD, public IPv4, **1.5 TB transfer in Sydney**: Sydney bundles include half the listed 3 TB) | 12.00 | AWS pricing page, 2026-12-07; billed hourly up to the monthly price |
| Static IP (attached) | 0.00 | "Included in all Lightsail plans". Release it at teardown |
| Data transfer within 1.5 TB | 0.00 | Not expected to be exceeded by a demo |
| Let's Encrypt certificate | 0.00 | |
| Snapshots | 0.00 | None planned ($0.05/GB-month if created) |
| **Subtotal** | **12.00** | |
| GST 10% (AWS Australia charges GST to Australian accounts) | 1.20 | AWS tax help page |
| **Total incl. GST** | **13.20** | |
| **In AUD at 1.52 AUD/USD** (frankfurter.dev 1.5225 on 2026-12-04; open.er-api 1.5190 on 2026-12-07) | **≈ A$20.10** | |
| Card foreign-transaction fee, if your card charges one for USD (bank-dependent, commonly up to ~3%) | ≈ A$0.60 | Avoidable if AWS bills you in AUD; check Billing → Payment preferences |
| **Expected total** | **≈ A$20–21/month** | **A$29–30 below the A$50 limit.** A partial month costs proportionally less |

Not counted: any free-tier credit; domain (none); paid monitoring (none). A one-week demo costs about A$5. Exchange-rate movement of ±10% changes the total by about ±A$2.

## 0. Prerequisites: the admin must do this once (the blocker)

1. **Install AWS CLI v2** (≥ 2.32 for `aws login`; the official installer supports Intel Macs on macOS 11+):
   ```bash
   curl -fsSL "https://awscli.amazonaws.com/AWSCLIV2.pkg" -o /tmp/AWSCLIV2.pkg
   sudo installer -pkg /tmp/AWSCLIV2.pkg -target /
   aws --version
   ```
2. **Sign in** with your console identity. This gives temporary credentials, with no long-term keys stored on the Mac:
   ```bash
   aws login --region ap-southeast-2
   aws sts get-caller-identity
   ```
   Use an **IAM user/role with Lightsail permissions** (e.g. `lightsail:*` on your account) plus the `SignInLocalDevelopmentAccess` managed policy. The root user also works, but isn't recommended for routine use.
3. Optional but recommended: in the Billing console, create an **AWS Budget** at about US$30/month with email alerts (A$50 ≈ US$30 after GST). AWS Budgets has no separate charge for a basic cost budget on most accounts; check the console before creating it.

## 1. Provision (idempotent; reuses existing `tracelens-*` resources)

```bash
bash deploy/lightsail/provision.sh            # inventory + plan, no changes
bash deploy/lightsail/provision.sh --apply    # creates or reuses instance, static IP, key, firewall (PAID)
```

## 2. Deploy

```bash
IP=<static ip printed by provision.sh>
ssh -i ~/.ssh/tracelens-lightsail ubuntu@$IP 'cloud-init status --wait && docker compose version && swapon --show'
bash deploy/lightsail/ship-image.sh $IP       # verifies the same image ID remotely, writes .env, installs the watchdog cron, starts Compose
ssh -i ~/.ssh/tracelens-lightsail ubuntu@$IP 'cd /opt/tracelens && docker compose ps && docker compose logs caddy | grep -i certif'
```

## 3. Verify (from the Mac, TLS validation always on)

```bash
bash tests/e2e/verify_public.sh $IP
```

This checks:
- certificate trust in macOS curl, Python (certifi) and Chrome;
- the HTTP→HTTPS redirect, and that port 8502 is closed;
- all API checks and baseline predictions;
- the browser journey;
- the in-flight cap and rate limit;
- `docker compose restart` recovery, and that the same certificate is served afterwards;
- server memory and CPU snapshots.

Then record the Lightsail CPU and burst metrics for the test window:

```bash
for m in CPUUtilization BurstCapacityPercentage BurstCapacityTime; do
  aws lightsail get-instance-metric-data --region ap-southeast-2 --instance-name tracelens-1 --metric-name $m \
    --period 300 --start-time $(date -u -v-2H +%FT%TZ) --end-time $(date -u +%FT%TZ) --unit $( [ $m = BurstCapacityTime ] && echo Seconds || echo Percent ) \
    --statistics Maximum Average --query 'metricData[].[timestamp,average,maximum]' --output text; done
```

## Operations

| Task | Command (on the instance, in `/opt/tracelens`) |
|---|---|
| Status | `docker compose ps` · `journalctl -t tracelens-healthwatch -n 12 --no-pager -o cat` |
| Logs | `docker compose logs -f --tail 100` (json-file rotation 10 MB × 3 per container) |
| Restart | `docker compose restart` (containers also restart on crash/reboot: `restart: unless-stopped`, Docker enabled at boot; the watchdog restarts an *unhealthy* app) |
| Release a new version | On the Mac: commit → `docker compose build` → `bash scripts/verify_docker.sh` → `bash deploy/lightsail/ship-image.sh $IP` |
| Roll back | Set `TRACELENS_TAG=<previous sha>` in `.env`, then run `docker compose up -d` (older images stay loaded) |
| Disk clean-up | `docker image prune -a --filter until=168h` (keeps the running image) |
| Your home IP changed (SSH refused) | Re-run `bash deploy/lightsail/provision.sh --apply` (it updates the SSH rule to your current IP), or use the Lightsail console's browser SSH |

**Monitoring:** the Lightsail console's instance metrics (CPU, burst capacity, network, status checks) are included in the plan. Optional email alarms need a verified email contact method (`aws lightsail create-contact-method`) and `aws lightsail put-alarm`; they're not created by default because they need your email address.

## Teardown (stops all charges)

```bash
aws lightsail delete-instance     --region ap-southeast-2 --instance-name tracelens-1
aws lightsail release-static-ip   --region ap-southeast-2 --static-ip-name tracelens-ip   # unattached static IPs are not free
aws lightsail delete-key-pair     --region ap-southeast-2 --key-pair-name tracelens-admin
aws lightsail get-instances --region ap-southeast-2 --query 'instances[].name'; aws lightsail get-static-ips --region ap-southeast-2 --query 'staticIps[].name'   # expect []
aws lightsail get-instance-snapshots --region ap-southeast-2 --query 'instanceSnapshots[].name'                                                              # delete any listed
```

## Known limits

- Single instance and a single worker: there is no redundancy, and analyses run one at a time. At most 2 can be in flight (running + queued); anything more gets 429. Each client is limited to 20 analyses per minute.
- Uploaded images are processed in memory and not stored. Caddy and app access logs contain client IPs and paths, and they rotate.
- An IP-address certificate is tied to the static IP. Adding a domain later means setting `TRACELENS_SITE_ADDRESS` to the domain (the `shortlived` profile also works for domains).
- This is a research prototype. The UI's disclaimers apply.
