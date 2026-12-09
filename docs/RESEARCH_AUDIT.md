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

## Remaining work for the planned robustness evaluation (status: **pending**; step 1 done)

No training is needed. It's inference with the existing checkpoints, so it can run on the Mac CPU at no cost.

**Dataset access requirements**
- ClearML: configured on this Mac (2026-12-09); read-only metadata access works. Both versions' file hashes match upstream Hugging Face data states (data/README.md), so the hash-matched upstream files are an equivalent source. The research environment pins `clearml==2.1.12` (`requirements.txt`). Running `evaluate_*.py --dataset-id …` needs the project workspace's ClearML credentials. Alternatively, `--dataset-local-dir` takes a local copy of the original parquet shards (`data/README.md`).
- Exact versions: Tiny-GenImage v1.0 `fa50f8f521e84d869134e01276c31843` (7,000 official validation records; holdout generators Midjourney and Wukong) and X-AIGD-Labeled v1.0 `e89e43f6109e4020aac0952af699531b` (138 internal-validation, 2,419 test).
- Terms: confirm the dataset licences permit this use (see LICENSING.md; Tiny-GenImage may be non-commercial).
- Download warning: `scripts/verify_clearml_datasets.py` and `--dataset-id` both call `get_local_copy()`, which downloads the **whole** ClearML version. For metadata only, use `scripts/inspect_clearml_provenance.py`. Sizes and which revision matches are in `data/README.md` ("What a robustness evaluation will need to download").
- Environment: run natively with `requirements.txt` (`datasets`/`pyarrow` are deliberately absent from the deployed image). Never in or against the production server.

**Steps**
1. ✅ **Reproduce the clean baseline first. Done 2026-12-09: reproduced.** On CPU, using the hash-verified validation shards at upstream commit `6fe1304…`, the confusion matrices are identical and the AUROCs differ by under 10⁻⁶: overall 0.9457856, accuracy 0.8765714, held-out 0.8740117. Details: [outputs/baseline_reproduction/](../outputs/baseline_reproduction/README.md). `--dataset-local-dir` now accepts a folder holding only the `validation-*` shards.
2. **Fix the protocol before seeing results.** Commit the transformations and strengths (for example JPEG quality 95/75/50, downscale 0.5×/0.25× then back up, centre crop 80 %, Gaussian blur σ 1/2, Gaussian noise σ 0.02), the seed, and the metrics: AUROC, accuracy and fake-detection rate at the unchanged threshold 0.514108, split into seen and held-out generators.
3. **Add a perturbation option.** `evaluate_detector.py` and `evaluate_evidence.py` have none today. Add a deterministic `--perturbation` argument applied to the PIL image before normalisation, with unit tests showing that output is byte-identical when it isn't used.
4. **Run Stage 1** for each transformation; write to a new `outputs/robustness/stage1/<transform>/` directory, never over existing outputs.
5. **Run Stage 2** (`evaluate_evidence.py`, `checkpoints/deit_region_calibrated.pt`, existing category and localisation thresholds) on the 138-image internal split, noting it was used for selection. Optionally use the 2,419-image test split, noting it was inspected during development.
6. **Write up** in `docs/REPORT_RESULTS.md` (commands, seeds, output paths, caveats) and update the README limits. No threshold or deployed model changes without separate approval.

This hands-on task is also listed as pending in [LEARNING_BACKLOG.md](LEARNING_BACKLOG.md). Deploying the existing checkpoints did not complete it.
