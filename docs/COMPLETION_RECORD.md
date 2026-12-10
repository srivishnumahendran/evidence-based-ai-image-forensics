# TraceLens: technical completion record (2026-12-10)

This record covers the agreed technical scope of TraceLens v1.1. **Technical completion and publication clearance are separate.** This record is not legal clearance, does not choose a licence, and does not claim that TraceLens is a production-grade forensic tool. TraceLens is a research prototype: its outputs are model scores, not proof of an image's origin.

**Technical status: PENDING.** Everything is complete except two operational observations that can't happen before their scheduled times (see "Production verification"):

1. A successful **scheduled** run of the external uptime workflow.
2. The first **automatic production certificate renewal**: Caddy plans it for about 2026-12-10 14:04 UTC (11 Dec 01:04 AEDT); the current certificate expires 2026-12-13 21:21:51 UTC.

Neither needs code or research work.

## Delivered functionality

- **Web app:** FastAPI `server/` package and React frontend. It shows a Stage 1 prediction and the Stage 2 candidate evidence side by side, clearly separated, with a downloadable report. Verdict values are "Flagged as AI-generated" / "Not flagged as AI-generated".
- **Container:** a CPU-only Docker image. The optional VLM observation (Qwen2.5-VL) is off in the CPU deployment.
- **Deployment:** Amazon Lightsail (Sydney) behind Caddy. Caddy serves a Let's Encrypt IP-address certificate (`shortlived` profile, no domain).
- **Operations:**
  - A watchdog (`healthwatch.sh`, every 5 minutes) with a restart budget.
  - A Healthchecks.io heartbeat.
  - An external GitHub uptime and certificate probe (`.github/workflows/uptime.yml`).
- **CI:** `ci.yml` runs four jobs: frontend, backend, deployment scripts and container.

| Model | Checkpoint | SHA-256 | Decision rule |
|---|---|---|---|
| Stage 1 detector (DeiT-Tiny) | `checkpoints/deit_tiny_detector.pt` | `40a30bf116466afcd6a402e2d51b61607f69f811fa46b351bfe6459082858127` | threshold 0.5141081809997559 |
| Stage 2 artifact categories and regions (region-aware DeiT-Tiny) | `checkpoints/deit_region_calibrated.pt` | `e34135cec2b346050e9c35831e121566318af95969dfdd200d89974045dbc5fc` | category thresholds `[0.53, 0.16, 0.53, 0.82, 0.13, 0.57, 0.2]`; localisation 0.14 |

No model, threshold or checkpoint was changed in this release, and nothing was retrained.

## Reproduced baselines and completed evaluation

- **Stage 1, clean data:** reproduced on CPU on 2026-12-09 from hash-verified data. The confusion matrices are identical, and the AUROCs differ by less than 10⁻⁶.
  - Overall: AUROC 0.9458, accuracy 0.8766.
  - Held-out generators (Midjourney, Wukong): AUROC 0.8740.
  - Source: [outputs/baseline_reproduction/](../outputs/baseline_reproduction/README.md).
- **Stage 1, perturbation sensitivity:** 15/15 conditions run under a protocol fixed beforehand ([ROBUSTNESS_PROTOCOL.md](ROBUSTNESS_PROTOCOL.md)). Source: [outputs/robustness/stage1/](../outputs/robustness/stage1/README.md).
- **Stage 2, clean data:** validation figures reproduced the recorded values exactly.
  - Validation: macro F1 0.514 at the deployed thresholds.
  - Test: macro F1 0.382, global spatial AP 0.200, pointing accuracy 0.352.
  - Source: [outputs/stage2_clean_evaluation/](../outputs/stage2_clean_evaluation/README.md).
- **Not reproduced:** present-artifact AP. It is recorded as such in the [research audit](RESEARCH_AUDIT.md).

Details: [MODEL_CARD_STAGE1.md](MODEL_CARD_STAGE1.md), [MODEL_CARD_STAGE2.md](MODEL_CARD_STAGE2.md), [REPORT_RESULTS.md](REPORT_RESULTS.md), [RESEARCH_AUDIT.md](RESEARCH_AUDIT.md).

## Important model limitations

- **Stage 1 is fragile under everyday changes to an image.**
  - JPEG recompression hides AI images: recall falls from 83 % to 25 % at quality 50.
  - Downscaling to 128 px or less, or blur at radius 2, flags most real photos.
  - Detection is weaker on unseen generators: Midjourney 56 % on clean images.
  - Part of the signal may come from format, size or compression cues in the dataset.
- **Stage 2 is weak and coarse.**
  - Colour, commonsense and physics have test F1 of 0.11–0.16.
  - Texture and Semantics are flagged on most images.
  - Regions come from a 14 × 14 map, with mean IoU about 0.16.
  - The test split had been inspected during earlier development, so the test results are not blind.
  - Stage 2 is a separate model and does not explain the Stage 1 score.
- **Not established:**
  - calibration;
  - confidence intervals or significance testing;
  - Stage 2 robustness to perturbations;
  - real-world or social-media robustness;
  - independent external validation.

## Production verification, monitoring and certificate evidence

**Live deployment** (checked 2026-12-10 04:09 UTC):
- `https://16.178.65.23/api/ready` returns `ready:true` with normal TLS validation, and `/` returns 200.
- Service `tracelens` runs `tracelens:97334810d4ec`, image ID `sha256:a3a6f68db4c9bc6e57aaebafeda996c4e9d9bfc529fc91eedd6fd10fe0bc4ac8`. It is healthy and has not restarted since the deploy at 03:34:05 UTC.
- Caddy has not restarted since 2026-12-07 06:26:41 UTC.
- Watchdog: `OK … cert_hours_left=89 restarts_6h=0/3`, and each run logged "HEARTBEAT sent success signal".

**Commits** (recorded separately):

| Role | Commit |
|---|---|
| Build identity of the deployed image (OCI revision label) | `97334810d4ec065473439b6195d3ad6e90aff057` |
| Squash merge of PR #1 on `main` (image inputs identical to the build commit; only docs differ) | `a9cbe50d7d36417de518a97302b192323769c89f` |
| Squash merge of PR #2 on `main` (documentation only) | `92f95f06d6af2b947414e7ae37cb04ed0ac76af0` |

**Verification of release `97334810d4ec`:**
- Public smoke checks: API 31/31, browser 54/54, attribution link 200.
- Before deployment: pytest 142 passed, `verify_docker.sh` passed.
- Full public verification (`verify_public.sh`) last ran on 2026-12-07, against release `28a5744b7923`.
- Evidence: [EVIDENCE.md](EVIDENCE.md).

**Monitoring:**

| Layer | Verified | Not yet verified |
|---|---|---|
| Healthchecks.io heartbeat | Success pings accepted; a deliberate failure signal produced an email the owner received (2026-12-09) | |
| GitHub uptime workflow, **manual runs** | Normal run succeeded; the deliberate failure run 48466902533 failed only at the simulated step, and the owner confirmed receiving its email; a second normal run succeeded (2026-12-10) | |
| GitHub uptime workflow, **scheduled runs** | Workflow is `active`, on the default branch `main`, and parses; the same file ran manually | **No run with event `schedule` observed yet.** See EVIDENCE "Closeout checks" |

**Certificate:**
- Served at 04:03 UTC: serial `06601630686A70D9FBF5128A3911EC92A5EF` from Let's Encrypt YE1, valid 2026-12-07 05:21:52 → 2026-12-13 21:21:51 UTC.
- Renewal schedule in Caddy's log (latest fetch 03:16:42 UTC):
  - Let's Encrypt renewal window 12:15:42–15:26:31 UTC.
  - Caddy's selected time 14:04:38 UTC.
  - Caddy rechecks the schedule after 10:14:44 UTC.
- No errors in the log.
- **Automatic renewal in production has not happened yet.** It has only been observed against the Pebble test server.

## Rollback procedure and retained assets

- **Roll back** (RUNBOOK "Operations → Roll back"): on the instance, run

  ```
  touch .maintenance
  sed -i 's/^TRACELENS_TAG=.*/TRACELENS_TAG=28a5744b7923/' .env
  docker compose up -d
  rm -f .maintenance
  ```

  Then, from the Mac, confirm `curl -fsS https://16.178.65.23/api/ready` reports `"ready":true` and run the checks in RUNBOOK "3. Verify".
- **Rollback image:** `tracelens:28a5744b7923` (ID `sha256:4eb2b214…`) is still loaded on the instance (checked 2026-12-10).
- **Release archives on the admin Mac** (`outputs/api/release/`, not in Git; both pass `shasum -c` on 2026-12-10):
  - `tracelens-97334810d4ec.tar.gz`, SHA-256 `91701eba…8ac9`.
  - `tracelens-28a5744b7923.tar.gz`, SHA-256 `55e52480…`.
- **Retained, not deleted:**
  - all checkpoints under `checkpoints/`;
  - evaluation outputs under `outputs/`;
  - the older release archives;
  - the dataset copies in `~/tracelens-eval/`.

## Ongoing maintenance and budget

**Budget:** A$50/month limit; expected cost about A$20–21/month (Lightsail `small_3_2` US$12 + GST). There are no other paid resources.

**Owner responsibilities:**
1. **Certificate:** check once after 2026-12-11 02:30 AEDT that it renewed (RUNBOOK "Certificate renewal: production follow-up"). After that, Caddy renews automatically about every 6 days. The watchdog, heartbeat and uptime probe all alert once fewer than 48 hours remain.
2. **Alerts:** act on heartbeat and uptime-failure emails using the RUNBOOK. Don't loop restarts or force certificate issuance.
3. **Keep the schedule alive:** GitHub pauses scheduled workflows after 60 days without repository activity. Re-enable the workflow from the Actions tab if that happens.
4. **SSH access:** if the home IP changes, re-run `provision.sh --apply` or use browser SSH.
5. **Disk clean-up:** `docker image prune -a` also deletes the rollback image. Prefer `docker image prune`, which removes only untagged images. The rollback archive stays on the Mac.
6. **Shutdown:** when the demo is no longer wanted, follow RUNBOOK "Teardown" to stop all charges.

## Outstanding publication and licence decisions (unresolved)

These are not technical tasks, and none has been decided. Details are in [LICENSING.md](LICENSING.md) part C:

- Ownership and permission to publish the work under the UTS 32040 subject terms and any partner agreement. The owner did the work alone; that alone does not settle ownership.
- Whether CC BY-NC-SA 4.0 (Tiny-GenImage) affects the Stage 1 weights, and the terms of the Kaggle original and of the dataset's real images.
- What form of CC BY 4.0 notice the Stage 2 weights need (X-AIGD).
- Generator output terms for the 55 committed dataset-derived images and the screenshots.
- ImageNet terms behind the pretrained DeiT weights, and which timm revision was used.
- Whether to keep redistributing the checkpoints, and under what licence. No licence has been chosen, so the default "all rights reserved" applies.

**A release tag is deferred while these remain open.**

## Deliberately excluded from this release

- Retraining, threshold changes, Stage 2 perturbation testing, confidence intervals, and independent external validation.
- New features, a domain name, IPv6 certificate coverage, sustained-capacity measurement, redundancy, and portfolio work.
- Regenerating the README screenshots. They predate the wording change and are labelled as historical.
- Root MFA and team-contact tasks, excluded at the owner's request.
