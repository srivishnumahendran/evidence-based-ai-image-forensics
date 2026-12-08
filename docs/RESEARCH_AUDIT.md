# TraceLens — Research artifact audit (2026-12-08)

This audit checks which tracked files support the research claims in the README, and what the planned robustness evaluation still needs. Nothing was retrained or re-run for it. The deployed checkpoints and thresholds are unchanged.

## README claims and their evidence

Each value was read back from the tracked file listed (Git-tracked under `outputs/`, produced by the saved SageMaker runs).

| README claim | Value in file | File (field) | Status |
|---|---|---|---|
| Stage 1 DeiT-Tiny internal-validation AUROC 0.9725 | 0.972527 | `outputs/stage1/deit_tiny_full/summary.json` (`best_internal_val_auroc`) | ✅ supported |
| Stage 1 threshold 0.514108 | 0.5141082 | same file (`best_threshold`); also in the checkpoint | ✅ supported |
| Separate evaluation: AUROC 0.9458, accuracy 0.8766 | 0.945786, 0.876571 | `outputs/stage1_evaluation/deit_tiny/final_evaluation.json` (`splits.overall`) | ✅ supported |
| AUROC 0.8740 on generators withheld from training (Midjourney, Wukong) | 0.874013 | same file (`splits.unseen.auroc`); per-generator rows in `per_generator_metrics.csv` (`is_holdout=True` for Midjourney and Wukong; fake detection rate 0.560 and 0.716) | ✅ supported |
| Stage 2 global spatial AP 0.2257, pointing accuracy 0.4046, artifact macro F1 0.4449 | 0.225716, 0.404580, 0.444938 | `outputs/stage2/region_checkpoint_comparison.json` (`Region model - best spatial AP`); spatial AP also in `outputs/stage2/deit_region_full/summary.json` | ✅ supported, **with the README's caveat**: the 138-image internal split was also used for checkpoint and threshold selection, so these are optimistic |
| Category and localisation thresholds | as in README | `outputs/stage2/region_threshold_calibration.json`, checkpoint | ✅ supported (same caveat) |
| VLM is qualitative and has made unsupported claims | review notes | `outputs/vlm/step75_category_review/results.json`, `docs/REPORT_RESULTS.md` | ✅ qualitative evidence only |
| CPU deployment reproduces the GPU predictions | drift ≤ 4.2e-7 | `outputs/vlm/step78_live_crops/summary.json` vs `tests/test_server.py`, `verify_api.py`, public verification | ✅ supported (2 images: a regression check, not an accuracy measure) |

Metric-family caution (kept from `docs/REPORT_RESULTS.md`): training summaries report *tuned* macro F1 around 0.51, while the checkpoint comparison reports 0.42–0.44. They use different selection and threshold protocols and must not be mixed.

## What the evidence does **not** support

- Robustness to everyday transformations: JPEG recompression, resizing, cropping, blur, noise, screenshots, social-media pipelines. **No such evaluation exists** in `outputs/`, `src/` or `scripts/`. The only matches for "blur" are VLM text descriptions.
- Generalisation beyond the two held-out generators, and any independent external validation (`docs/REPORT_RESULTS.md` §6 says this is still needed).
- Calibrated probabilities. Scores are model outputs compared with a threshold.
- Stage 2 performance on an untouched test set. X-AIGD test data was inspected during development (handover guide).

## Remaining work for the planned robustness evaluation (status: **pending**)

No training is needed. This is inference on existing checkpoints, which a CPU can run for the 7,000-image Tiny-GenImage validation set, so it needs no paid compute.

1. **Data access:** neither dataset is on this Mac. They load through ClearML dataset IDs (`fa50f8f5…`, `e89e43f6…`) and need the project's ClearML credentials, or a local copy via `resolve_dataset_root(local_dir=…)`. Confirm the datasets' terms allow this use (see [LICENSING.md](LICENSING.md)).
2. **Protocol, fixed before looking at results:** the transformations and strengths (e.g. JPEG quality 95/75/50, downscale 0.5×/0.25×, centre crop, Gaussian blur σ 1/2, noise), applied to the same Stage 1 evaluation split. Report AUROC, accuracy at the **unchanged** 0.514108 threshold, and per-generator fake-detection rate, separately for seen and held-out generators.
3. **Stage 2:** report how pointing accuracy and spatial AP change on X-AIGD under the same transformations, using the existing thresholds. State that the validation split was used for selection.
4. **Write-up:** add the results to `docs/REPORT_RESULTS.md` with the script, seeds and output files, and update the README limits. Thresholds stay as deployed unless a separate, explicitly approved change is made.

This hands-on task is also listed as pending in [LEARNING_BACKLOG.md](LEARNING_BACKLOG.md). Deploying the existing checkpoints did not complete it.
