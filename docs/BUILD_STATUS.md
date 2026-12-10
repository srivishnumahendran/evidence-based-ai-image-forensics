# TraceLens — Build Status

**Last updated:** 2026-12-10 (wording-correction release candidate verified locally, not deployed; heartbeat alerting active and tested) · **v1.1 deployed and publicly verified at <https://16.178.65.23/>** (Let's Encrypt certificate for the IP address; no domain).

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

## Release closeout (2026-12-08)

| Item | Status |
|---|---|
| Public HTTPS from the admin Mac, normal validation | ✅ curl (system trust) and Python/certifi strict: issuer Let's Encrypt `YE1`, SAN `IP Address:16.178.65.23`, expires **2026-12-13 21:21:51 UTC (14 Dec 08:21 AEDT)**; `/api/health` and `/api/ready` 200. A mismatch seen from another tool's *proxied* environment is inconclusive (an intercepting proxy may present its own certificate or a different address) and is not evidence of an origin fault |
| Production certificate renewal | ⏳ **Scheduled, not yet observed.** ARI window 2026-12-10 12:15–15:26 UTC; Caddy selected 14:03 UTC. **Check on 11 Dec 2026** with the commands in RUNBOOK "Certificate renewal: production follow-up". Renewal has only been *observed* on the Pebble test server |
| Expiry/health alerts reaching a person | ✅ **Heartbeat active and tested (2026-12-09).** Watchdog → free Healthchecks.io check (period 5 min, grace 10 min, email). Real success ping accepted; a deliberate failure signal produced a "down" email that the owner **confirmed receiving at 12:27 AEDT**, and a down state on the dashboard; scheduled success pings resumed at 01:30 UTC. ⏳ The independent external GitHub probe (`uptime.yml`) is **pending**: not active until on `main`, and not yet tested |
| Scoped non-root AWS identity | ✅ `tracelens-operator` validated by a real sign-in on 2026-12-08 (`validate-operator.sh`: 9 passed, 0 failed); all AWS work now uses `--profile tracelens-operator`. Root MFA: owner to confirm |
| SSH from the admin Mac | ✅ Restored 2026-12-08: port 22 rule changed from the old home IP `<previous-admin-ip>/32` to `<admin-ip>/32` (plus Lightsail browser SSH); 80/443 unchanged; site stayed up |
| Licensing | ❌ No licence chosen; ownership under the UTS 32040 terms unconfirmed. Upstream licence statements verified at the matched revisions and attribution added ([ATTRIBUTION.md](../ATTRIBUTION.md)) on 2026-12-09; open questions in [LICENSING.md](LICENSING.md) part C |
| Watchdog | Safeguards unchanged. The 2 restarts recorded by the test race were left to expire from the 6 h budget (not reset) |
| Evaluation | ✅ Stage 1 clean evaluation reproduced; Stage 1 perturbation sensitivity measured; Stage 2 clean validation (reproduced) and test evaluation complete (2026-12-09). Stage 2 perturbation testing and confidence intervals **not performed — outside this release's scope**. No retraining in this release. Model cards: [Stage 1](MODEL_CARD_STAGE1.md), [Stage 2](MODEL_CARD_STAGE2.md); audit: [RESEARCH_AUDIT.md](RESEARCH_AUDIT.md) |

## Known issues and limits

1. **Root user:** the initial deployment used root through `aws login` (temporary credentials; no access keys exist). Since 2026-12-08 operations use the validated `tracelens-operator` identity.
2. The IP certificate lasts ~6 days and covers **IPv4 only**. The instance is also reachable on IPv6, where browsers would get a name-mismatch error; nobody is pointed at the IPv6 address.
3. The watchdog restarted both containers once during the deliberate `docker compose restart` test (a race with the manual restart, logged as `RECOVER`). Fixed afterwards: restarts now need the failure to persist for 60 s, and a `.maintenance` flag pauses the watchdog during manual operations (14/14 scenario tests). The fixed script is installed on the instance.
4. Cloud latency (warm median 2.0–2.3 s per analysis) was measured with almost no CPU burst credit on a new instance. Sustained throughput has **not** been measured; a single worker processes one analysis at a time.
5. Production certificate renewal is unobserved (expiry 2026-12-13 21:21:51 UTC; 115 h left on 2026-12-09 01:30 UTC). The heartbeat now emails on a certificate under 48 h; the external GitHub probe is still pending.
6. No licence has been chosen, and the ownership of the research code and checkpoints is unconfirmed ([LICENSING.md](LICENSING.md)).
7. **The deployed site still shows the old result wording** ("Authentic", "AI probability", "Probability map", "calibrated threshold", "evidence behind that estimate"). The corrections are implemented and verified in the local release candidate `97334810d4ec` (below), which is **not deployed**.
8. The README screenshots (`docs/screenshots/`) predate the wording change; they still show "Authentic"/"Probability map"-era labels. They weren't replaced because they contain dataset-derived images; regenerating them is optional follow-up.

## Release candidate (2026-12-10, local only, not deployed)

| Item | Value |
|---|---|
| Source commit | `97334810d4ec065473439b6195d3ad6e90aff057` (branch `tracelens/dev`) |
| Image | `tracelens:97334810d4ec`, ID `sha256:a3a6f68db4c9bc6e57aaebafeda996c4e9d9bfc529fc91eedd6fd10fe0bc4ac8` |
| Archive | `outputs/api/release/tracelens-97334810d4ec.tar.gz` (not in Git), SHA-256 `91701eba90be80aa47afdccec5010ef39ce20753bbbd2c9c381bead39e718ac9` |
| Verification | pytest 142 passed; frontend lint + build; `verify_docker.sh` all passed (API 31/31 before and after restart, browser 54/54 incl. axe light/dark, request behaviour 11/11); layout check light/dark/390 px 21/21. Details: [EVIDENCE.md](EVIDENCE.md) "Release candidate v1.1 + wording corrections" |
| Production | Unchanged: still `tracelens:28a5744b7923`; rollback image and archive intact |
| Before deploying it | Merge PR #1 first: the footer link points to `ATTRIBUTION.md` on `main`, which 404s until the merge (it resolves on `tracelens/dev`). Then ship with `ship-image.sh` per the RUNBOOK |

## Release blockers vs follow-up (2026-12-09)

Merging PR #1 doesn't newly publish anything: the repository is public, and the checkpoints have been on `main` since before v1.1. "Blocker" here means something that must be settled before v1.1 is announced as a finished public portfolio release.

**Release blockers**
1. **Production certificate renewal observed.** Check on 11 Dec, before expiry at 2026-12-13 21:21 UTC (RUNBOOK "Certificate renewal: production follow-up"); otherwise the README's live-demo link breaks.
2. **Ownership and permission** to publish the project's code and checkpoints as this portfolio under the UTS 32040 subject terms and any partner agreement (LICENSING.md part C, first row). The owner did the work alone; legal ownership still depends on those terms.
3. **Dataset provenance and licence obligations** for the public checkpoints and the 55 committed dataset-derived images. The owner states the sources (`TheKernel01/Tiny-GenImage`, `Coxy7/X-AIGD`); ClearML file hashes match upstream Tiny-GenImage from `6fe130484ab9` and X-AIGD from `8f012bc35e4f` (post-fix `labeled_test`), checked 2026-12-09 without downloading data. The cards at those revisions state CC BY-NC-SA 4.0 and CC BY 4.0 (verified 2026-12-09); X-AIGD attribution for the committed images is now in ATTRIBUTION.md. Still open: NC/SA effect on the weights, generator-output terms, ImageNet terms (LICENSING.md part C).

**Follow-up (not release-blocking)**
- Licence choice per layer (LICENSING.md part D); until then the default "all rights reserved" applies.
- Evaluation record (RESEARCH_AUDIT.md), complete for this release. Step 1, the clean Stage 1 baseline, **reproduced on 2026-12-09** ([outputs/baseline_reproduction/](../outputs/baseline_reproduction/README.md)). Steps 2–4 are done: the protocol is fixed ([ROBUSTNESS_PROTOCOL.md](ROBUSTNESS_PROTOCOL.md)), `--perturbation` is implemented, and the **Stage 1 robustness matrix ran on 2026-12-09** (15/15 conditions; [outputs/robustness/stage1/](../outputs/robustness/stage1/README.md); findings in [REPORT_RESULTS.md](REPORT_RESULTS.md)). The **Stage 2 clean evaluation** of the deployed region model also ran on 2026-12-09: validation reproduced the record exactly, and these are the first test results ([outputs/stage2_clean_evaluation/](../outputs/stage2_clean_evaluation/README.md)). **Stage 2 perturbation testing and confidence intervals were not performed; they are outside this release's agreed scope.** No model, threshold or protocol was changed.
- **Deploy the verified wording-correction candidate** `97334810d4ec` after PR #1 is merged (not done; production still serves the old wording). Additional research (Stage 2 perturbations, confidence intervals, retraining) is outside this release's scope.
- Open licence and publication questions: the seven rows in [LICENSING.md](LICENSING.md) part C (UTS ownership terms; NC/SA effect on the Stage 1 weights and the Kaggle original's terms; Tiny-GenImage real-image source; CC BY notice form for the Stage 2 weights; generator output terms for the committed images; ImageNet terms and timm revision; whether to keep redistributing the weights). No licence has been chosen.
- External GitHub uptime probe: activate and test after the merge (RUNBOOK "Alerting").
- Root MFA confirmation (security hygiene; urgent but independent of the release).
- IPv6 certificate coverage, sustained-capacity measurement, the single instance (Known issues).

## Owner actions

1. **11 Dec 2026:** run the renewal check (RUNBOOK "Certificate renewal: production follow-up"). If fewer than 48 h remain without renewal, follow its 5 steps; don't force issuance repeatedly.
2. ✅ Done 2026-12-09: Healthchecks.io heartbeat set up and its failure email confirmed.
3. Confirm root MFA is enabled.
4. Make the licensing decisions in [LICENSING.md](LICENSING.md).
5. ✅ Evaluations for this release are complete ([RESEARCH_AUDIT.md](RESEARCH_AUDIT.md)); further research is outside the release scope.
6. Review PR #1 and, if happy, squash-merge it yourself with the prepared message. After the merge, test the external probe with `simulate_failure`.
