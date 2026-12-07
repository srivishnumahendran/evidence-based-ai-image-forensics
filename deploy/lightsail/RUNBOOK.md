# TraceLens on Amazon Lightsail: runbook

**Status (2026-12-07): deployed and publicly verified at <https://16.178.65.23/>.** Release `28a5744b7923` (image `sha256:4eb2b214…5fde`). Resource IDs, provenance and costs are also in [docs/BUILD_STATUS.md](../../docs/BUILD_STATUS.md); test results in [docs/EVIDENCE.md](../../docs/EVIDENCE.md).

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
| Instance | `tracelens-1` (`i-0dc63fb2cc7543084`), Linux/Unix, Ubuntu 24.04 LTS, bundle `small_3_2` (US$12, 2 GB, 2 vCPU, 60 GB, 1,536 GB transfer, public IPv4) |
| Static IP | `tracelens-ip` = `16.178.65.23` |
| SSH key | `tracelens-admin` (RSA-4096, generated locally at `~/.ssh/tracelens-lightsail`; only the public key is uploaded; fingerprint `fa:11:c3:b7:09:05:20:d4:af:90:39:5f:0b:9a:07:c3`) |
| Firewall | TCP 80 and 443 open to everyone (IPv4 and IPv6); TCP 22 only from the admin's current IP/32 plus Lightsail browser SSH (`lightsail-connect`); nothing else |
| Public URL | `https://16.178.65.23/` |

## HTTPS on a bare IP address (no domain)

- **Let's Encrypt** issues IP-address certificates only under the **`shortlived` profile**, which gives about 6 days of validity. This has been generally available since 2026-01-15. The production ACME directory advertises `shortlived` (checked 2026-12-07).
- **Caddy's default** for an IP site is its *internal, untrusted* CA. That's why the Caddyfile sets `tls { issuer acme { dir {$TRACELENS_ACME_CA}; profile shortlived } }` explicitly. `caddy adapt` confirms the IP's only issuer is Let's Encrypt production with `profile: shortlived`.
- **`default_sni` is required.** Browsers send no SNI for IP URLs, and behind Lightsail NAT plus Docker port forwarding, Caddy only sees its container address. A local reproduction showed that without `default_sni` every handshake fails (`tlsv1 alert internal error`), and with it they succeed.
- **Renewal** is automatic and handled by Caddy (ACME Renewal Information plus Caddy's own lifetime checks). Renewed certificates are hot-swapped without a restart. No cron job or Certbot is needed. This was tested with Caddy 2.11.9 and Pebble on 240 s certificates: it renewed every ~2.3 min, the served serial changed, and strict verification passed throughout.
- **Persistence:** certificates and the ACME account live in the `caddy_data` volume. A restart reloads them instead of re-issuing. **Never run `docker compose down -v`** on the server: it deletes certificates and risks Let's Encrypt rate limits.
- **Watchdog:** `healthwatch.sh` (cron, every 5 min) logs the hours left on the certificate and warns below 24 h. Caddy normally renews with about 2 days left, so the warning means renewal is failing. A certificate or TLS problem **never** restarts the app (see "Watchdog" below).
- **Not used:** self-signed or staging certificates, or browser-warning bypasses. To rehearse issuance against Let's Encrypt **staging** first, set `TRACELENS_ACME_CA=https://acme-staging-v02.api.letsencrypt.org/directory` in `.env`. A staging certificate is **not** a successful deployment, so switch back to production and verify trust afterwards.

### Certificate renewal procedure

| Situation | Action |
|---|---|
| Normal | Nothing to do. Check with `journalctl -t tracelens-healthwatch -n 5` (`cert_hours_left`) and `docker compose logs caddy \| grep -i certif` |
| `cert_hours_left` < 24 or a renewal error in the Caddy log | `docker compose logs caddy` → check that port 80/443 are open in the Lightsail firewall and that the static IP is still attached → `docker compose restart caddy`, which retries immediately using the stored account |
| Certificate expired | Same as above. While it's expired, browsers will show an error: do not tell users to bypass it |
| Static IP changed (new IP) | Update `TRACELENS_SITE_ADDRESS` in `.env`, then run `docker compose up -d`. Caddy obtains a certificate for the new IP |

## Measured requirements

| Metric | Local Docker (Intel Mac, 12 CPUs) | Lightsail `small_3_2` (2026-12-07) |
|---|---|---|
| Image | 1.70 GiB unpacked; 421 MB gzip release archive (was 2.41 GiB / 589 MB before v1.1) | same image ID; transfer + load took ~2 min 20 s |
| Container memory, idle after warm-up | 341 MiB | 381–428 MiB |
| Memory during API checks | highest 2 s sample 451 MiB | cgroup peak 562 MiB; host 1,023 MiB available, swap 0 |
| 4 concurrent ~19 MP uploads (cap 2) | — | 2 × 429, 2 × 200 (6.9 s, 9.1 s); app 643 MiB, cgroup peak 969 MiB; host 820 MiB available; swap 0 |
| Warm analysis latency (client side, 5 requests) | median 1.34 s / 1.09 s | median 2.34 s / 1.98 s (range 1.77–2.94 s; includes ~1.3 MB upload + 3.7 MB response over the internet) |
| Restart to ready | liveness ~5 s, ready <1.5 s later | public `/api/ready` 200 again 9 s after `docker compose restart`; same certificate served |
| Instance CPU during the tests (Lightsail metric, 5-min buckets) | — | average 13.9 % / 12.8 %, maximum 41.8 % / 37.9 % |
| Burst capacity during the tests | — | **0 %** at first (new instance), 0.19 % / 33 s afterwards |

The Lightsail latencies were measured with almost no burst credit, so they are close to baseline-CPU behaviour for this bundle. They describe single requests, not sustained capacity. No throughput figure is claimed: one worker processes one analysis at a time, with at most 2 in flight.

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

## 0. Prerequisites (done once on 2026-12-07)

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

`ship-image.sh` deploys the newest verified release in `outputs/api/release/` (override with `RELEASE=<12-char tag>`). It refuses to run if any image input (`server/`, `src/`, `frontend/`, `Dockerfile`, requirements…) differs between the release's build commit and `HEAD`, or is uncommitted. It checks the archive SHA-256 on both ends and requires the loaded image ID to equal the verified one. On a fresh instance, `setup-instance.sh` runs as the Lightsail launch script; Lightsail runs launch scripts with `/bin/sh`, so the script re-executes itself under bash (the first launch failed with `set: Illegal option -o pipefail` before this fix, and was completed by running `sudo sh /tmp/setup-instance.sh` once over SSH).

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
| Restart | `touch .maintenance && docker compose restart; rm -f .maintenance` (the flag stops the watchdog "recovering" containers you are restarting; containers also restart on crash/reboot: `restart: unless-stopped`, Docker enabled at boot) |
| Release a new version | On the Mac: commit → `docker compose build` → `bash scripts/verify_docker.sh` → `bash deploy/lightsail/ship-image.sh $IP` |
| Roll back | `releases.log` lists previous tags. `touch .maintenance; sed -i 's/^TRACELENS_TAG=.*/TRACELENS_TAG=<previous tag>/' .env; docker compose up -d; rm -f .maintenance` (older images stay loaded until pruned). For the first release there is no earlier image: roll back by shipping an earlier verified archive with `RELEASE=<tag> bash deploy/lightsail/ship-image.sh 16.178.65.23` |
| Disk clean-up | `docker image prune -a --filter until=168h` (keeps the running image) |
| Your home IP changed (SSH refused) | Re-run `bash deploy/lightsail/provision.sh --apply` (it updates the SSH rule to your current IP), or use the Lightsail console's browser SSH |

### Watchdog (`healthwatch.sh`, cron every 5 min, logs to `journalctl -t tracelens-healthwatch`)

| Layer | Detects | Action |
|---|---|---|
| APP | Docker health of `tracelens`: missing, exited, unhealthy | Re-checks after 60 s; if still failing, restarts **only the app**, at most 3 restarts per 6 h (state in `.healthwatch-restarts`), then logs `ESCALATE` and stops restarting |
| EDGE | Caddy container down; HTTPS readiness via `127.0.0.1:443` with full verification, classified by curl exit code (TLS/certificate 35/51/53/54/58/59/60/…, refused 7, timeout 28, proxy HTTP error) | Restarts Caddy only if its container is not running (same budget). TLS, certificate, timeout and proxy errors are **logged, never restarted** |
| CERT | Hours left on the served certificate; under 24 h also probes the Let's Encrypt API | Logs whether the CA is reachable from the host. Never restarts anything |
| Host | disk ≥ 85 %, available memory, load | Logged |

`MAINTENANCE` in the log means the `.maintenance` flag was present; `TRANSIENT` means a failure cleared within the 60 s re-check. Scenario tests: `tests/deploy/test_healthwatch.sh` (14 scenarios, stubbed Docker/curl/openssl).

**Monitoring:** the Lightsail console's instance metrics (CPU, burst capacity, network, status checks) are included in the plan. Optional email alarms need a verified email contact method (`aws lightsail create-contact-method`) and `aws lightsail put-alarm`; they're not created by default because they need your email address.

## Teardown (stops all charges)

```bash
export AWS_PROFILE=tracelens PATH="$PATH:$HOME/aws-cli"   # after `aws login --profile tracelens`
aws lightsail delete-instance     --region ap-southeast-2 --instance-name tracelens-1
aws lightsail release-static-ip   --region ap-southeast-2 --static-ip-name tracelens-ip   # unattached static IPs are not free
aws lightsail delete-key-pair     --region ap-southeast-2 --key-pair-name tracelens-admin
aws lightsail get-instances --region ap-southeast-2 --query 'instances[].name'; aws lightsail get-static-ips --region ap-southeast-2 --query 'staticIps[].name'   # expect []
aws lightsail get-instance-snapshots --region ap-southeast-2 --query 'instanceSnapshots[].name'                                                              # delete any listed
```

## Known limits

- The certificate covers the IPv4 address only. The instance also has a public IPv6 address (`2406:da1c:1a85:1600:a911:a26:d998:b25f`), which would show a name-mismatch error; only the IPv4 URL is published.
- AWS operations so far used the root user via `aws login`. Create an IAM identity with Lightsail-only permissions before routine use.

- Single instance and a single worker: there is no redundancy, and analyses run one at a time. At most 2 can be in flight (running + queued); anything more gets 429. Each client is limited to 20 analyses per minute.
- Uploads are held only for the request (in memory, or a temporary file over 1 MB that is deleted afterwards) and are not stored. Caddy and app access logs contain client IPs and paths, and they rotate.
- An IP-address certificate is tied to the static IP. Adding a domain later means setting `TRACELENS_SITE_ADDRESS` to the domain (the `shortlived` profile also works for domains).
- This is a research prototype. The UI's disclaimers apply.
