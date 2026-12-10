# Model card: Stage 2 artifact-category and candidate-region model

**Status:** research prototype, deployed in the TraceLens demo. Last reviewed 2026-12-09. This card records only what the repository evidences. It doesn't grant any licence (see [LICENSING.md](LICENSING.md)).

**What this model is not:**
- It doesn't explain the Stage 1 detector. The two are separate networks, and the deployed verdict comes only from Stage 1 ([MODEL_CARD_STAGE1.md](MODEL_CARD_STAGE1.md)).
- Its regions are coarse 14 × 14 candidate cells, not pixel-level forensic localisation.
- Neither its category scores nor its regions establish an image's origin.

## Identity

| Field | Value |
|---|---|
| File | `checkpoints/deit_region_calibrated.pt` (tracked in Git; blob `f0bd1ef5…`) |
| SHA-256 | `e34135cec2b346050e9c35831e121566318af95969dfdd200d89974045dbc5fc` |
| Stored metadata | `model_type` `deit_forensics_spatial`, `best_epoch` 21, `seed` 42, `image_size` 224, `patch_grid` 14, `last_n_blocks` 2, `stage1_checkpoint` `checkpoints/deit_tiny_detector.pt`, `dataset_id` `e89e43f6109e4020aac0952af699531b`, `val_spatial_ap` 0.2257, `val_pointing_accuracy` 0.4046, `artifact_thresholds`, `localization_threshold` 0.14, `calibration_split` "X-AIGD UID-grouped internal validation, seed 42", `calibration_method` "Per-artifact F1 and global spatial F1" |
| Loading | `torch.load(weights_only=True)`, `load_state_dict(strict=True)` (`server/config.py`, `src/inference/pipeline.py`) |
| Author | Trained by the repository owner, who did this project work alone (UTS 32040 Industry Project, 2026). Legal ownership and reuse terms are open ([LICENSING.md](LICENSING.md)) |

## Architecture and lineage

- **Architecture:** `DeiTForensicsSpatialDecoder` (`src/models/deit_forensics_spatial.py`). It uses a DeiT-Tiny backbone with three heads:
  - a CLS-token artifact head with 7 sigmoid outputs;
  - a patch head of 3 × 3 conv, GELU and 1 × 1 conv over the 14 × 14 patch tokens, giving **7 × 14 × 14** sigmoid maps;
  - an authenticity head that the deployed app **doesn't use**.
- **Lineage, checked by comparing weights on 2026-12-09:**
  1. The model is initialised from the Stage 1 detector `deit_tiny_detector.pt`.
  2. During X-AIGD training, only the last 2 transformer blocks (10–11), the final norm and the new heads changed. Blocks 0–9 and the patch embedding are identical to Stage 1.
  3. The weights are **identical** to `checkpoints/deit_region_full_best_spatial_ap.pt`, the epoch-21 checkpoint with the best internal-validation spatial AP in run `deit_region_full`.
  4. The deployed file adds the calibrated thresholds to that checkpoint's metadata.
  5. The script that wrote the deployed file isn't in the repository. The calibration record is `outputs/stage2/region_threshold_calibration.json`.
- **Training:** `src/training/train_evidence_region.py`, on AWS SageMaker GPU.
  - Recorded: seed 42, `last_n_blocks` 2, best validation loss at epoch 11, best spatial AP at epoch 21 (`outputs/stage2/deit_region_full/summary.json`, `history.csv`).
  - The script's defaults: AdamW lr 3e-5, weight decay 0.01, batch 16, up to 30 epochs, loss weights artifact 1.0, localisation 0.5, distribution 0.1.
  - The exact command line of the run isn't recorded.

## Data and split roles

Source: X-AIGD labelled splits (`Coxy7/X-AIGD`, via ClearML version `e89e43f6…`). Its file hashes match the upstream post-fix data state from commit `8f012bc35e4f` (details: [data/README.md](../data/README.md)). The labelled splits contain AI-generated images only.

| Role | Data | Size |
|---|---|---|
| Training | `labeled_train`, UID-grouped split (`GroupShuffleSplit`, `val_fraction` 0.15, seed 42) | 780 images |
| Epoch selection, all thresholds | Internal validation, same split | 138 images (86 UIDs, 5 generators) |
| Test, measured 2026-12-09 | `labeled_test` | 2,419 images (1,290 UIDs, 13 generators, 8 of them not in train or validation) |

- **Split separation:** there is no UID overlap between the three sets.
- **Inspected test split:** `labeled_test` was inspected during earlier development, with an earlier model. It isn't an untouched test set.

**Category positives** (edge/shape, texture, colour, symbol/text, semantics, commonsense, physics):

| Split | Edge/shape | Texture | Colour | Symbol/text | Semantics | Commonsense | Physics |
|---|---:|---:|---:|---:|---:|---:|---:|
| Validation | 91 | 43 | 7 | 32 | 67 | 13 | 9 |
| Test | 1,608 | 568 | 126 | 563 | 1,116 | 291 | 181 |

Images with no annotated category: 13 in validation and 247 in test.

## Preprocessing and decision rules

- **Input:** RGB, `Resize((224, 224))`, `ToTensor`, ImageNet normalisation, as in Stage 1.
- **Training targets:** annotation polygons rasterised to masks, then pooled to the 14 × 14 grid.
- **Category flag:** set when the category score is at or above its threshold. Thresholds, in the order above:

  | Edge/shape | Texture | Colour | Symbol/text | Semantics | Commonsense | Physics |
  |---:|---:|---:|---:|---:|---:|---:|
  | 0.53 | 0.16 | 0.53 | 0.82 | 0.13 | 0.57 | 0.20 |

  They were chosen per category for F1 on the 138 validation images, which have only 7–91 positives per category.
- **Candidate regions:** the app takes the 14 × 14 map of the highest-scoring category and resizes it to the image. It outlines up to 3 regions above the localisation threshold **0.14**, which was chosen on the same validation images.
- **Scores:** sigmoid outputs. They aren't calibrated probabilities.

## Measured results (clean images only)

Figures are rounded once, to the decimals shown, from the full-precision values in the cited result files.

Measured on 2026-12-09 with the protocol fixed beforehand ([STAGE2_EVALUATION_PROTOCOL.md](STAGE2_EVALUATION_PROTOCOL.md)), using the stored thresholds unchanged. Single run, point estimates, no confidence intervals or significance tests. Full tables: [outputs/stage2_clean_evaluation/](../outputs/stage2_clean_evaluation/README.md).

**Category prediction (image level, multi-label), at the deployed thresholds:**

| Metric | Validation (138, used for selection) | Test (2,419, inspected earlier) |
|---|---:|---:|
| Macro F1 / micro F1 | 0.514 / 0.646 | 0.382 / 0.542 |
| mAP macro (threshold-free) | 0.451 | 0.375 |
| Exact-match accuracy | 0.080 | 0.041 |

**Candidate regions (14 × 14 grid):**

| Metric | Validation | Test |
|---|---:|---:|
| Global spatial AP | 0.226 | 0.200 |
| Pointing accuracy (peak cell inside annotation) | 0.405 | 0.352 |
| Mean IoU per annotated map at 0.14 | 0.173 | 0.157 |

**Validation reproduces the training record exactly:**
- Global spatial AP 0.2257, pointing 0.4046, and macro F1 0.4449 at a fixed 0.5 threshold. Note that 0.4449 is a different operating point from the 0.514 above.
- The per-category values and the calibration record also match.

**Present-artifact AP is not reproduced:**
- Historical record: 0.3706. Reconstruction: 0.3666. Its original definition isn't in the repository.
- It isn't reported as a headline metric here.
- The historical value is kept as recorded in `outputs/stage2/region_checkpoint_comparison.json` and [REPORT_RESULTS.md](REPORT_RESULTS.md).

**Per-category test results** (precision / recall / F1):

| Category | Precision / recall / F1 | Predicted (images) | Annotated (images) |
|---|---:|---:|---:|
| Edge/shape | 0.745 / 0.874 / 0.805 | 1,886 | 1,608 |
| Texture | 0.256 / 0.919 / 0.400 | 2,041 | 568 |
| Colour | 0.090 / 0.143 / 0.111 | 199 | 126 |
| Symbol/text | 0.692 / 0.304 / 0.422 | 247 | 563 |
| Semantics | 0.467 / 0.987 / 0.634 | 2,359 | 1,116 |
| Commonsense | 0.163 / 0.134 / 0.147 | 240 | 291 |
| Physics | 0.093 / 0.470 / 0.155 | 915 | 181 |

**Observed differences, not explained causes:**
- Test scores are lower than validation scores.
- Two possible contributors weren't tested separately:
  - the epoch and every threshold were selected on the validation images;
  - the test set includes 8 generators absent from training and validation.
- This comparison doesn't establish which, if either, is responsible.

## Known weaknesses

- **Overprediction:** at the deployed thresholds, Semantics is flagged on 2,359 of 2,419 test images and Texture on 2,041. A flag for these categories therefore carries little information.
- **Underprediction:** Symbol/text recall is 0.30 on test.
- **Weak categories:** colour, commonsense and physics have test F1 0.11–0.16. Their validation support was 7–13 images, so their thresholds are poorly determined.
- **Coarse localisation:**
  - Each cell covers 1/14 of the image width and height.
  - The peak cell falls inside the annotation for about a third of annotated test maps.
  - Mean IoU is 0.16.
  - A highlighted region is a candidate area for a person to inspect, not a located defect.
- **Untested:**
  - Perturbation robustness (compression, resizing, blur, noise) and confidence intervals were **not performed**. They are outside this release's agreed evaluation scope.
  - Real photographs: the model was trained and tested on AI-generated images only, so its category flags on real photos are unmeasured.
  - Per-generator test results were not pre-registered and aren't reported.

## Intended experimental use

- **Research demonstration** of multi-label perceptual-artifact categories and coarse candidate regions on AI-generated images similar to X-AIGD.
- **Use in the UI:** the outputs are shown to help a person decide where to look, alongside and separately from the Stage 1 verdict.

## Unsupported uses

- Explaining or justifying the Stage 1 verdict.
- Proving that an image is AI-generated, or that a specific defect exists.
- Pixel-level localisation.
- Any automated decision about people or content.
- Treating scores as probabilities.
- Use on real photographs as evidence of manipulation.

## Reproduction

Clean evaluation as run on 2026-12-09. Data: `labeled_train` and `labeled_test` parquet files from `Coxy7/X-AIGD` at `8f012bc35e4f…`, re-hashed against the recorded SHA-256s. The split is rebuilt by the evaluator; `scripts/verify_xaigd_split.py` checks it.

```bash
HF_DATASETS_CACHE=~/tracelens-eval/hf-datasets-cache HF_HUB_OFFLINE=1 HF_DATASETS_OFFLINE=1 \
~/tracelens-eval/venv/bin/python -m src.evaluation.evaluate_evidence \
  --checkpoint checkpoints/deit_region_calibrated.pt \
  --dataset-local-dir ~/tracelens-eval/data/xaigd_8f012bc35e4f \
  --hf-cache-dir ~/tracelens-eval/hf-datasets-cache --split {val|test} \
  --batch-size 16 --num-workers 4 --results-dir <new empty directory>
```

**Environment constraints:**
- Python 3.12.7 and torch 2.2.2 / torchvision 0.17.2 on CPU, with timm 1.0.3, datasets 4.2.0 and scikit-learn 1.9.1, in a separate venv (Intel Mac).
- `requirements.txt` is unchanged, and the evaluator refuses to overwrite existing results.
- Training ran on SageMaker GPU and isn't reproduced here.
