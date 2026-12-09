# Stage 2 clean-evaluation protocol (fixed 2026-12-09, before any Stage 2 inference)

This protocol evaluates the **deployed** Stage 2 region model on clean X-AIGD images. It is fixed before inference and is not changed after seeing results. No threshold, checkpoint or split is tuned.

## Important caveats (state with every result)

- **The 138-image internal validation split was used for model and threshold selection.** The epoch, the 7 category thresholds and the 0.14 localisation threshold were all chosen on it. Its results are **not** an independent estimate.
- **The 2,419-image `labeled_test` split was inspected during earlier development** (an earlier classification-only model, `deit_forensics.pt`, was evaluated on it). It is **not a newly untouched test set**.
- **No test result is currently recorded for the deployed region model.** The test numbers produced here are the first for this checkpoint, so there is no historical test baseline to compare against.
- **Localisation is a 14 × 14 candidate-region grid** over the image stretched to 224 × 224 (one cell = 16 × 16 px of the resized image). It is not pixel-level forensic localisation. A highlighted region doesn't explain the Stage 1 detector's decision; the two are separate models.

## 1. Fixed inputs

| Item | Value |
|---|---|
| Checkpoint | `checkpoints/deit_region_calibrated.pt`, SHA-256 `e34135cec2b346050e9c35831e121566318af95969dfdd200d89974045dbc5fc`, the one production loads (`server/config.py` `REGION_CHECKPOINT`). `model_type` `deit_forensics_spatial` (`DeiTForensicsSpatialDecoder`: DeiT-Tiny, CLS-token artifact head, 3×3 conv + GELU + 1×1 conv patch head). Weights are the best-spatial-AP checkpoint (epoch 21, stored `val_spatial_ap` 0.2257163). **Not** the earlier classification-only `deit_forensics.pt` |
| Category order | `low-level-edge_shape`, `low-level-texture`, `low-level-color`, `low-level-symbol`, `high-level-semantics`, `cognitive-level-commonsense`, `cognitive-level-physics` (`src/constants.py`) |
| Category thresholds | From the checkpoint, unchanged: `[0.53, 0.16, 0.53, 0.82, 0.13, 0.57, 0.20]` (stored as `0.5299999999999999`, … `0.19999999999999996`) |
| Localisation threshold | From the checkpoint, unchanged: `0.14` |
| Preprocessing | `Resize((224, 224))`, `ToTensor`, ImageNet normalisation. The same in `src/datasets/xaigd.py`, `src/inference/pipeline.py` and the evaluator |
| Dataset | `Coxy7/X-AIGD` at commit `8f012bc35e4fecdff0566613f16953f1b7e3394a` (post-2026-03-12 fix; byte-identical in ClearML version `e89e43f6…`). `data/labeled_train-00000-of-00001.parquet` 1,228,506,864 B, SHA-256 `e2237b34c1e0dd80b5012d1db28c5580eaccdb350978248652569f07bcde5710`. `data/labeled_test-00000-of-00001.parquet` 3,488,049,189 B, SHA-256 `f86630ae51ef1103de204c879ad74d70bacaeca258489f2c32102851344a5c75` ([data/provenance/](../data/provenance/)). Hashes are re-verified after download |
| Environment | The isolated CPU venv used for Stage 1 (Python 3.12.7, torch 2.2.2, torchvision 0.17.2, timm 1.0.3, datasets 4.2.0, pyarrow 21.0.0, scikit-learn 1.9.1, Pillow 11.3.0), offline |

## 2. Splits and expected counts

- **Validation (138):** reconstructed with the original code, `split_labeled_train(val_fraction=0.15, seed=42)` in `src/datasets/xaigd.py`. It takes 128 `GroupShuffleSplit` candidates grouped by `uid`, applies the per-category minimum counts and the 10–20 % size check, and picks the candidate whose category prevalence is closest to the overall. The file order and filtering are unchanged; no deduplication and no exclusion.
- **Expected:** 918 `labeled_train` images, split into **780 train / 138 validation**. Validation positives per category, in the order above: **91, 43, 7, 32, 67, 13, 9** (historical calibration record), so **262** annotated (image, category) maps. Train and validation UIDs must be disjoint.
- **Test:** all **2,419** `labeled_test` images, in file order.
- **Overlap check (reported):** UIDs shared between `labeled_train` and `labeled_test`, and duplicate UIDs within each split. They are reported, not removed.
- **Mismatch rule:** any count or split mismatch stops the run for investigation.

## 3. Targets and empty masks (existing code, unchanged)

- **Image-level category targets** come from polygon annotations with a known category and at least 3 valid points. Other annotations are ignored, as in training.
- **Grid targets:** polygons are rasterised at the stored image size and area-pooled to 14 × 14. A cell is a positive ground-truth cell if its covered fraction is > 0.
- **Empty maps** (an image–category pair with no positive cell) are excluded from per-map localisation metrics and pointing accuracy. They count as negatives in global spatial AP and in the pooled-cell metrics.

## 4. Metrics

**Classification (image level, multi-label, 7 categories)** at the deployed thresholds, plus at 0.5 for the historical comparison. Implemented by `multilabel_metrics` and `per_category_table`:
- **Per category:** support, predicted positives, precision, recall, F1 and classification AP.
- **Aggregates:** macro (unweighted mean over the 7 categories), micro (pooled over all image–category decisions) and support-weighted precision, recall and F1; mAP (macro, micro, weighted); exact-match accuracy; Hamming loss.

**Localisation (native 14 × 14 grid)**:
- **Per-map metrics** at the deployed 0.14 threshold (and 0.5 for history), from `localization_metrics`. For each annotated map: IoU, cell precision, recall and F1, averaged over maps and per category.
- **Pointing accuracy:** the share of annotated maps whose highest-probability cell is a ground-truth cell. It needs no threshold.
- **Global spatial AP:** average precision over every cell of every category map. This is the training script's `val_global_spatial_ap`, the selection metric.
- **Reconstructed, exploratory:**
  - *Present-artifact AP:* AP over the cells of annotated maps only.
  - *Pooled-cell ("all-map") metrics at 0.10 and 0.14:* precision, recall, F1, IoU, predicted fraction and ground-truth fraction over all cells.
  - *Per-category spatial AP and present-artifact AP.*
  - The scripts that produced the historical values of these aren't in the repository, so the definitions are reconstructions.

**Undefined values** (zero denominator, or AP without positive cells) are reported as **undefined**, never as 0. The existing `localization_metrics` and `multilabel_metrics` substitute 0; the per-category tables convert those cases to undefined. Every count and support is reported.

## 5. Historical comparison (validation only, same checkpoint weights)

Historical values for these weights on the 138-image split: `outputs/stage2/deit_region_full/history.csv` epoch 21 (metrics defined in `src/training/train_evidence_region.py`), `outputs/stage2/region_threshold_calibration.json` and `region_per_category_validation.json`. They came from a GPU run on SageMaker.

**Primary criteria** (definitions in repository code):

| Metric | Historical |
|---|---|
| Global spatial AP | 0.2257163422552029 |
| Pointing accuracy | 0.40458015267175573 (106 / 262) |
| Artifact macro F1 @ 0.5 | 0.4449381677069454 |
| Artifact micro F1 @ 0.5 | 0.6164874551971327 |
| Localisation mean IoU @ 0.5 | 0.01668579561170531 |
| Localisation mean pixel F1 @ 0.5 | 0.026739202408627143 |
| Per-category F1 @ 0.5 | 0.8454, 0.4200, 0.2222, 0.7222, 0.5873, 0.2222, 0.0952 |

- **EXACT:** all within 1e-6.
- **REPRODUCED WITHIN NUMERICAL TOLERANCE:** global spatial AP within 0.002; pointing accuracy within one map (1/262); macro F1 @ 0.5 within 0.01; micro F1 @ 0.5 within 0.005; IoU and pixel F1 @ 0.5 within 0.002. Small differences are expected from CPU vs GPU arithmetic and the torch version.
- **NOT REPRODUCED:** anything outside those tolerances, or any count mismatch. Investigate the checkpoint, data, split, preprocessing and environment; do not relabel it as reproduced.

**Secondary** (definition standard, but the producing script isn't in the repository): calibrated per-category F1 at the deployed thresholds, historically 0.8526, 0.5309, 0.2353, 0.8421, 0.6633, 0.2500, 0.2273. Reported with differences. A mismatch would mean the calibration script used a different comparison (`>` vs `≥`) or definition; it isn't a reproduction failure by itself.

**Exploratory** (reconstructed definitions):
- Present-artifact AP: 0.3706375803833034.
- Pooled cells at 0.10: F1 0.27476, IoU 0.15926, precision 0.19429, recall 0.46898, predicted fraction 0.11733, ground-truth fraction 0.04861.
- Pooled cells at 0.14: F1 0.29204, IoU 0.17099, precision 0.24956, recall 0.35195, predicted fraction 0.06855.
- Per-category spatial AP and present-artifact AP (`region_per_category_validation.json`).

A match confirms a reconstruction; a mismatch is reported as definition uncertainty.

**Test:** no historical result exists for this checkpoint, so none is invented. Validation-to-test differences are reported descriptively. Because the validation split selected the thresholds, a lower test score is expected and isn't by itself evidence of a defect.

## 6. Runs and outputs

- **Commands:** `python -m src.evaluation.evaluate_evidence --checkpoint checkpoints/deit_region_calibrated.pt --dataset-local-dir <verified data> --split val` (then `--split test`), with `--batch-size 16 --num-workers 4`. No threshold overrides.
- **Results:** `outputs/stage2_clean_evaluation/{val,test}/`. The evaluator refuses to overwrite existing results.
- **Per-image predictions:** written as `.npz` under `~/tracelens-eval/`, outside Git.
- **Committed:** compact numerical results and documentation only. No images, masks, caches, credentials or private paths.
