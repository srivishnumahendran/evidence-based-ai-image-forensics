# TraceLens — Research artifact audit (2026-12-08, updated 2026-12-09)

This audit checks which tracked files support the research claims in the README, and records the evaluations run on 2026-12-09. Nothing was retrained. Model cards: [Stage 1](MODEL_CARD_STAGE1.md), [Stage 2](MODEL_CARD_STAGE2.md). The deployed checkpoints and thresholds are unchanged.

## README claims and their evidence

Each value was read back from the tracked file listed (Git-tracked under `outputs/`, produced by the saved SageMaker runs).

| README claim | Value in file | File (field) | Status |
|---|---|---|---|
| Stage 1 DeiT-Tiny internal-validation AUROC 0.9725 | 0.972527 | `outputs/stage1/deit_tiny_full/summary.json` (`best_internal_val_auroc`) | ✅ supported |
| Stage 1 threshold 0.514108 | 0.5141082 | same file (`best_threshold`); also in the checkpoint | ✅ supported |
| Separate evaluation: AUROC 0.9458, accuracy 0.8766 | 0.945786, 0.876571 | `outputs/stage1_evaluation/deit_tiny/final_evaluation.json` (`splits.overall`) | ✅ supported |
| AUROC 0.8740 on generators withheld from training (Midjourney, Wukong) | 0.874013 | same file (`splits.unseen.auroc`); per-generator rows in `per_generator_metrics.csv` (`is_holdout=True` for Midjourney and Wukong; fake detection rate 0.560 and 0.716) | ✅ supported |
| Stage 2 validation: global spatial AP 0.226, pointing accuracy 0.405, macro F1 0.445 at a fixed 0.5 threshold | 0.225716, 0.404580, 0.444938 | `outputs/stage2/region_checkpoint_comparison.json` (`Region model - best spatial AP`); spatial AP also in `outputs/stage2/deit_region_full/summary.json`; re-measured exactly in `outputs/stage2_clean_evaluation/val/` | ✅ supported and reproduced 2026-12-09, **with the caveat** that the 138-image split selected the checkpoint and thresholds, so these are optimistic |
| Stage 2 validation macro F1 0.514 at the deployed thresholds | 0.51450 | `outputs/stage2_clean_evaluation/val/final_evidence_evaluation.json`; identical to the calibration record | ✅ supported (same caveat). A different operating point from the 0.445 above |
| Stage 2 test: macro F1 0.382, spatial AP 0.200, pointing 0.352; Semantics/Texture flagged on most images; Symbol/text recall 0.30 | as stated | `outputs/stage2_clean_evaluation/test/` | ✅ supported; the split was inspected during earlier development, so not blind |
| Stage 1 clean evaluation reproduced; perturbation sensitivity | as stated | `outputs/baseline_reproduction/`, `outputs/robustness/stage1/` | ✅ supported (single run, no confidence intervals) |
| Present-artifact AP 0.3706 (REPORT_RESULTS only, not in the README) | 0.3706 recorded; 0.3666 reconstructed | `outputs/stage2/region_checkpoint_comparison.json`; `outputs/stage2_clean_evaluation/run_record.json` | ⚠️ **not reproduced**: the original definition isn't in the repository. The record is kept unchanged; not a headline metric |
| Category and localisation thresholds | as in README | `outputs/stage2/region_threshold_calibration.json`, checkpoint | ✅ supported (same caveat) |
| VLM is qualitative and has made unsupported claims | review notes | `outputs/vlm/step75_category_review/results.json`, `docs/REPORT_RESULTS.md` | ✅ qualitative evidence only |
| CPU deployment reproduces the GPU predictions | drift ≤ 4.2e-7 | `outputs/vlm/step78_live_crops/summary.json` vs `tests/test_server.py`, `verify_api.py`, public verification | ✅ supported (2 images: a regression check, not an accuracy measure) |

Metric-family caution (kept from `docs/REPORT_RESULTS.md`): training summaries report *tuned* macro F1 around 0.51, while the checkpoint comparison reports 0.42–0.44. They use different selection and threshold protocols and must not be mixed.

## What the evidence does **not** support

- Robustness to everyday transformations. Stage 1 sensitivity to synthetic JPEG, resizing, blur, noise and brightness changes was measured on 2026-12-09 and shows large failures (README, REPORT_RESULTS). Cropping, screenshots and social-media pipelines are untested, and Stage 2 was not perturbation-tested.
- Generalisation beyond the two held-out generators, and any independent external validation (`docs/REPORT_RESULTS.md` §6 says this is still needed).
- Calibrated probabilities. Scores are model outputs compared with a threshold.
- Stage 2 performance on an untouched test set. X-AIGD test data was inspected during development (handover guide); the 2026-12-09 test results are on that split.
- Stage 2 regions as explanations of Stage 1 decisions: they come from a separate model.
- Causes of the validation-to-test change in Stage 2 scores. Threshold selection on validation and generator shift are possible contributors, not established explanations.
- Statistical significance of any difference: no confidence intervals or tests were computed.

## Evaluation work (status 2026-12-09: Stage 1 clean reproduction and robustness **done**; Stage 2 clean evaluation **done**; Stage 2 perturbation testing and confidence intervals **not performed — outside this release's agreed evaluation scope**)

No training is needed. It's inference with the existing checkpoints, so it can run on the Mac CPU at no cost.

**Dataset access requirements**
- ClearML: configured on this Mac (2026-12-09); read-only metadata access works. Both versions' file hashes match upstream Hugging Face data states (data/README.md), so the hash-matched upstream files are an equivalent source. The research environment pins `clearml==2.1.12` (`requirements.txt`). Running `evaluate_*.py --dataset-id …` needs the project workspace's ClearML credentials. Alternatively, `--dataset-local-dir` takes a local copy of the original parquet shards (`data/README.md`).
- Exact versions: Tiny-GenImage v1.0 `fa50f8f521e84d869134e01276c31843` (7,000 official validation records; holdout generators Midjourney and Wukong) and X-AIGD-Labeled v1.0 `e89e43f6109e4020aac0952af699531b` (138 internal-validation, 2,419 test).
- Terms: confirm the dataset licences permit this use (see LICENSING.md; Tiny-GenImage may be non-commercial).
- Download warning: `scripts/verify_clearml_datasets.py` and `--dataset-id` both call `get_local_copy()`, which downloads the **whole** ClearML version. For metadata only, use `scripts/inspect_clearml_provenance.py`. Sizes and which revision matches are in `data/README.md` ("What a robustness evaluation will need to download").
- Environment: run natively with `requirements.txt` (`datasets`/`pyarrow` are deliberately absent from the deployed image). Never in or against the production server.
- **Evaluation environment compatibility (this Intel Mac):** torch 2.2.2 / torchvision 0.17.2, in a separate venv outside the repository (`~/tracelens-eval/venv`). PyTorch has no macOS x86_64 builds after 2.2.2. The clean baseline reproduced in this environment, so it is accepted **for evaluation on this machine only**. The project's `requirements.txt` pin (torch 2.8.0) is unchanged. Versions are listed in [ROBUSTNESS_PROTOCOL.md](ROBUSTNESS_PROTOCOL.md) §5.

**Steps**
1. ✅ **Reproduce the clean baseline first. Done 2026-12-09: reproduced.** On CPU, using the hash-verified validation shards at upstream commit `6fe1304…`, the confusion matrices are identical and the AUROCs differ by under 10⁻⁶: overall 0.9457856, accuracy 0.8765714, held-out 0.8740117. Details: [outputs/baseline_reproduction/](../outputs/baseline_reproduction/README.md). `--dataset-local-dir` now accepts a folder holding only the `validation-*` shards.
2. ✅ **Fix the protocol before seeing results. Done 2026-12-09:** [ROBUSTNESS_PROTOCOL.md](ROBUSTNESS_PROTOCOL.md), committed (`f46ec6b`) before any perturbed inference. It defines 15 conditions (clean control; JPEG q90/70/50; longest edge 256/128/64; blur r0.5/1/2; noise σ 0.01/0.03/0.05; brightness ×0.7/×1.3), the threshold 0.5141081809997559, seed 42, and the metrics. It's a sensitivity evaluation with no pass/fail target.
3. ✅ **Add a perturbation option. Done 2026-12-09:** `--perturbation none|KIND:VALUE` and `--seed` in `src/evaluation/evaluate_detector.py`, implemented in `src/evaluation/perturbations.py`. Without the option the path is unchanged. The evaluator refuses to overwrite an existing result. Tests: `tests/test_robustness_perturbations.py`. A clean-control regression check (`--perturbation none` and no option) reproduced the baseline metrics exactly.
4. ✅ **Run Stage 1. Done 2026-12-09:** all 15 conditions completed (2,218 s on CPU); every count and consistency check passed, and the clean control matched the baseline exactly. Results: [outputs/robustness/stage1/](../outputs/robustness/stage1/README.md); write-up: [REPORT_RESULTS.md](REPORT_RESULTS.md). Main sensitivities: JPEG (overall AUROC −0.25 at q50), downscaling to ≤128 px and blur r2.0 (real-image false-positive rate 84–97 %), noise on held-out generators (−0.25 at σ 0.05). Real and fake images differ in format and size, which confounds interpretation. Originally planned as: run each of the 15 conditions, each into a new `outputs/robustness/stage1/<condition_id>/` directory, never over existing outputs. Differences from the baseline are computed by `scripts/summarize_robustness.py`. Command per condition (IDs and specs in `PROTOCOL_CONDITIONS`):
   ```
   HF_DATASETS_CACHE=~/tracelens-eval/hf-datasets-cache HF_HUB_OFFLINE=1 HF_DATASETS_OFFLINE=1 \
   ~/tracelens-eval/venv/bin/python -m src.evaluation.evaluate_detector --model deit_tiny \
     --checkpoint checkpoints/deit_tiny_detector.pt \
     --dataset-local-dir ~/tracelens-eval/data/tiny_genimage_6fe130484ab9 \
     --hf-cache-dir ~/tracelens-eval/hf-datasets-cache --batch-size 64 --num-workers 4 \
     --seed 42 --perturbation <spec> --results-dir outputs/robustness/stage1/<condition_id>
   ```
5. **Stage 2.** ✅ **Clean evaluation done 2026-12-09** ([STAGE2_EVALUATION_PROTOCOL.md](STAGE2_EVALUATION_PROTOCOL.md), [outputs/stage2_clean_evaluation/](../outputs/stage2_clean_evaluation/README.md)): validation reproduced the record exactly; first test results for the deployed model (macro F1 0.382, spatial AP 0.200, pointing 0.352). **Stage 2 perturbation testing was not performed** and is outside this release's agreed evaluation scope. Originally planned as: run Stage 2 (`evaluate_evidence.py`, `checkpoints/deit_region_calibrated.pt`, existing category and localisation thresholds) on the 138-image internal split, noting it was used for selection. Optionally use the 2,419-image test split, noting it was inspected during development.
6. ✅ **Write up** (Stage 1 and the Stage 2 clean evaluation done 2026-12-09) in `docs/REPORT_RESULTS.md` (commands, seeds, output paths, caveats) and update the README limits. No threshold or deployed model changes without separate approval.

Retraining was never part of this release. Further research, such as Stage 2 perturbation testing, confidence intervals or retraining, is outside the release scope (see [LEARNING_BACKLOG.md](LEARNING_BACKLOG.md)).
