# Research record

TraceLens is built on the **Evidence-Based AI Image Forensics using Vision-Language Models** project (UTS 32040 Industry Project, 2026). This folder and the files listed below keep that research record. Their names are historical and are **not renamed**, because reports, logs and scripts refer to them by name.

## Handover and planning documents

| File | What it is |
|---|---|
| [handover/HANDOVER_GUIDE_2026-10-20.md](handover/HANDOVER_GUIDE_2026-10-20.md) | The project's handover guide, which was the root `README.md` until TraceLens v1.1. It covers SageMaker GPU running, the Qwen setup, datasets, validation figures and limitations. |
| [handover/TRAINING_SKELETON_README.md](handover/TRAINING_SKELETON_README.md) | The approved experimental design and training guide. Its original filename was `README.before_handover.md`; it was renamed because backup-style names are git-ignored. |
| [handover/README_STAGE92_93.txt](handover/README_STAGE92_93.txt), [handover/README_STAGE93B.txt](handover/README_STAGE93B.txt) | Install notes for the Stage 92–93 evidence review and the Stage 93B Qwen prompt repair. These shipped as ZIP bundles applied on SageMaker. |
| [FINAL_TRAINING_CHANGES.md](FINAL_TRAINING_CHANGES.md) | Final training corrections (datasets, Stage 1 and Stage 2 protocol). |
| [../ARCHITECTURE.md](../ARCHITECTURE.md), [../IMPROVEMENT_PLAN.md](../IMPROVEMENT_PLAN.md) | Model architecture and experiment logic; improvement plan. |
| [../REPORT_RESULTS.md](../REPORT_RESULTS.md), [../REPORT_EVIDENCE_MANIFEST.md](../REPORT_EVIDENCE_MANIFEST.md), [../SOURCES_README.md](../SOURCES_README.md) | Recorded validation results and where the authoritative originals live. |
| [../VLM_REVIEW_RUBRIC.md](../VLM_REVIEW_RUBRIC.md), [../VLM_V2_V3_COMPARISON.md](../VLM_V2_V3_COMPARISON.md) | How VLM observations were reviewed, and the v2 and v3 observer comparison. |
| [../CLEARML.md](../CLEARML.md) | ClearML dataset versions and access. |

## Historical file and folder names elsewhere in the repository

| Path | Meaning |
|---|---|
| `checkpoints/deit_tiny_detector.pt` | **Production** Stage 1 detector (DeiT-Tiny). SHA-256 `40a30bf1…8127`. |
| `checkpoints/deit_region_calibrated.pt` | **Production** Stage 2 region model with calibrated thresholds. SHA-256 `e34135ce…c5fc`. |
| `checkpoints/{resnet18,efficientnet_b0,mobilenet_v3_large}_detector.pt` | The other three Stage 1 candidates in the comparison. |
| `checkpoints/deit_region_*`, `deit_spatial_*`, `deit_forensics.pt` | Stage 2 variants from the ablations (full, artifact15, spatial decoder, balanced loss). |
| `checkpoints/smoke_*.pt` | Small smoke-test checkpoints from pipeline bring-up. These are not results. |
| `outputs/stage1*/`, `outputs/stage2*/` | Training and evaluation outputs per stage. |
| `outputs/vlm/stepNN_*` | Outputs of numbered development steps (e.g. `step78_live_crops` holds the baseline images and `summary.json` used by the regression tests). |
| `outputs/improvement/`, `outputs/authenticity_drift/`, `outputs/qa/` | Final pre-packaging checks, Stage 1 vs Stage 2 drift and QA. |
| `outputs/streamlit/` | Output from the retired Streamlit demo. |
| `scripts/apply_*`, `scripts/install_qwen_observer_v2.py`, `scripts/fix_frontend_labels.py`, `scripts/run_*` and `scripts/restart_and_test_fast_improvements.py` | One-off patch and installer scripts from the SageMaker handover. They edited the old single-file `api_server.py` and **must not be run** against TraceLens v1.1 (see [`scripts/README.md`](../../scripts/README.md)). |
| `report_archive/` (git-ignored) | Local backups (`*.before_*`), retired files and evidence ZIPs. |

## Recorded results

The figures in [../REPORT_RESULTS.md](../REPORT_RESULTS.md) come from saved SageMaker experiment logs. They were **not re-run** for TraceLens. TraceLens only re-checks that CPU inference reproduces two saved predictions within 1e-3 (`tests/test_server.py`, `tests/e2e/verify_api.py`).
