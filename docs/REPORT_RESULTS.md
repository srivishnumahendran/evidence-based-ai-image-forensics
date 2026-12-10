# Recorded Experimental Results — Report Reference

**Status:** Collected from the owner's SageMaker logs through 20 October 2026. These are records of the experiments, **not newly reproduced measurements**. Original outputs in the SageMaker repository are authoritative. **Exceptions:** the Stage 1 test-set evaluation of `deit_tiny_detector.pt` was independently re-run on 2026-12-09 and reproduced, with identical confusion matrices and AUROC within 10⁻⁶ ([outputs/baseline_reproduction/](../outputs/baseline_reproduction/README.md)). The Stage 1 robustness evaluation and the Stage 2 clean validation and test evaluation below are new measurements from 2026-12-09.

## Research goal and separation of responsibilities

- Stage 1: classify image as AI-generated or authentic, using a **separate** DeiT-Tiny detector.
- Stage 2: predict multiple artifact categories and localise **candidate** evidence using 7 × 14 × 14 patch maps.
- Stage 3: Qwen2.5-VL-3B-Instruct gives an **experimental, fallible** visual observation from the original image and an unaltered crop.
- Neither Stage 2 nor the VLM is a causal explanation of Stage 1, and none proves origin.

## Stage 1 — Tiny-GenImage

Internal training 21,600 images; internal validation 2,400. Generator IDs 4 (Midjourney) and 8 (Wukong) were withheld from Stage 1 training. Detector checkpoint selected on internal validation.

| Detector | Best epoch | Internal val AUROC | Internal val accuracy | Internal FPR |
|---|---:|---:|---:|---:|
| ResNet18 | 9 | 0.9654 | 0.9042 | 0.1021 |
| EfficientNet-B0 | 11 | 0.9550 | 0.8871 | 0.1164 |
| MobileNetV3-Large | 10 | 0.9614 | 0.8938 | 0.1057 |
| DeiT-Tiny | 2 | 0.9725 | 0.9187 | 0.0743 |

**Separate Stage 1 evaluation (recorded earlier; metrics are not from internal validation):**

| Detector | Overall AUROC | Accuracy | Unseen-generator AUROC |
|---|---:|---:|---:|
| ResNet18 | 0.9261 | 0.8526 | 0.8375 |
| EfficientNet-B0 | 0.9082 | 0.8261 | 0.8010 |
| MobileNetV3-Large | 0.9160 | 0.8434 | 0.8071 |
| DeiT-Tiny | 0.9458 | 0.8766 | 0.8740 |

**Deployed:** `checkpoints/deit_tiny_detector.pt`, internal validation threshold **0.514108**. Evaluated probabilities are classifier scores and should not be presented as calibrated probabilities of true provenance.

## Stage 1 robustness (sensitivity) evaluation — measured 2026-12-09

**This is a new measurement, not a SageMaker record.** It followed the protocol fixed before any perturbed inference ([ROBUSTNESS_PROTOCOL.md](ROBUSTNESS_PROTOCOL.md)). The 15 conditions were run on the 7,000 hash-verified official validation images, with the unchanged deployed detector and fixed threshold 0.5141081809997559, on CPU. Each perturbation was applied alone to the decoded image before the unchanged preprocessing. The clean control reproduced the baseline exactly (identical confusion matrices, AUROC difference 0). Full tables, including per-subset accuracy, precision, recall, F1 and per-generator rates: [outputs/robustness/stage1/summary.md](../outputs/robustness/stage1/summary.md).

| Condition | Overall AUROC (Δ abs) | Held-out AUROC (Δ abs) | Real-image FPR % (Δ pp) |
|---|---|---|---|
| `clean` | 0.9458 | 0.8740 | 7.9 |
| `jpeg_q90` | 0.8433 (−0.102) | 0.8027 (−0.071) | 8.1 (+0.2) |
| `jpeg_q70` | 0.7488 (−0.197) | 0.7709 (−0.103) | 5.7 (−2.2) |
| `jpeg_q50` | 0.6924 (−0.253) | 0.7368 (−0.137) | 3.0 (−4.9) |
| `resize_max256` | 0.9540 (+0.008) | 0.8897 (+0.016) | 5.4 (−2.5) |
| `resize_max128` | 0.7512 (−0.195) | 0.6832 (−0.191) | 84.1 (+76.2) |
| `resize_max64` | 0.7093 (−0.237) | 0.6188 (−0.255) | 96.8 (+88.9) |
| `blur_r0.5` | 0.9529 (+0.007) | 0.8930 (+0.019) | 5.7 (−2.2) |
| `blur_r1.0` | 0.9501 (+0.004) | 0.8674 (−0.007) | 10.9 (+3.0) |
| `blur_r2.0` | 0.7466 (−0.199) | 0.4380 (−0.436) | 90.9 (+83.0) |
| `noise_s0.01` | 0.9334 (−0.012) | 0.8685 (−0.006) | 6.4 (−1.5) |
| `noise_s0.03` | 0.8821 (−0.064) | 0.7104 (−0.164) | 7.9 (+0.0) |
| `noise_s0.05` | 0.8385 (−0.107) | 0.6272 (−0.247) | 12.8 (+4.9) |
| `brightness_x0.7` | 0.9305 (−0.015) | 0.8537 (−0.020) | 16.8 (+8.9) |
| `brightness_x1.3` | 0.9327 (−0.013) | 0.8443 (−0.030) | 5.1 (−2.8) |

Δ AUROC is an absolute difference from `clean`; rate changes are percentage points (pp). **Rounding convention (all results documents):** each figure is rounded once, to the number of decimals shown, from the full-precision value in the saved JSON/CSV result file (Python formatting of the stored value); figures are never re-rounded from already-rounded text. Two deltas in an earlier version of this section were re-rounded and were corrected on 2026-12-10 (`jpeg_q90` −0.103 → −0.102; seen-generator Δ under noise σ 0.05 −0.052 → −0.051). The real-image false-positive rate is over the same 3,500 real images in every subset.

**Observed findings (descriptive, single run, no significance testing)**
1. **JPEG recompression causes the largest consistent drop in ranking quality** (overall AUROC −0.102 at quality 90, −0.253 at quality 50). At the fixed threshold it pushes fakes towards "real": overall recall falls from 83.2 % to 24.9 % at q50, while the real-image FPR *falls* to 3.0 %. BigGAN detection falls from 97.2 % to 29.2 % already at q90.
2. **Strong downscaling (longest edge ≤ 128 px) and blur radius 2 push real images towards "fake".** The real-image FPR is 84.1 % at 128 px, 96.8 % at 64 px and 90.9 % at blur r2.0, so at the fixed threshold almost everything is flagged. Held-out AUROC under blur r2.0 is 0.438, **below 0.5**: held-out fakes then rank, on average, as *less* fake than the blurred real images.
3. **Noise hurts held-out generators far more than seen ones.** At σ 0.05, held-out AUROC changes by −0.247 versus −0.051 for seen generators. Midjourney detection falls from 56.0 % to 11.2 %.
4. **Mild conditions change AUROC little but shift the operating point.** Brightness ×0.7 changes overall AUROC by −0.015 but raises the real-image FPR from 7.9 % to 16.8 %. Blur r1.0 changes overall AUROC by +0.004 with FPR +3.0 pp.
5. **Small improvements:** `resize_max256` (+0.008 overall, +0.016 held-out AUROC) and `blur_r0.5` (+0.007, +0.019). They are small and shouldn't be read as genuine gains; in particular, `resize_max256` leaves ADM, BigGAN, GLIDE and VQDM images untouched while shrinking real, SD15, Wukong and Midjourney images.

**AUROC vs fixed-threshold metrics.** AUROC measures ranking quality independently of any threshold. Accuracy, precision, recall, F1, the false-positive rate and detection rates reflect the single threshold chosen on clean internal-validation data. Several conditions mainly move scores across that threshold, with a much smaller AUROC change (brightness, blur r1.0). Others reverse which errors dominate (JPEG lowers false positives while missing most fakes). No threshold was re-tuned.

**Interpretation limits**
- **Dataset confound:** in this split, real images are JPEG photos of about 500 px, while fakes are PNGs at fixed sizes per generator: BigGAN 128, ADM/GLIDE/VQDM 256, SD15/Wukong 512, Midjourney 1024. JPEG recompression re-encodes the reals but encodes the fakes for the first time. Downscaling and blur make reals look more like small or smooth generator outputs. The pattern is consistent with the detector partly using **format, compression or size cues**. These results **cannot establish** that it relies only on such shortcuts, nor that it learns only generation artefacts.
- **Blur radii are in stored-image pixels.** After the detector's resize to 224 px, the effective blur differs by source size: a 1024 px Midjourney image shrinks about 4.6×, which weakens the blur, while a 128 px BigGAN image is enlarged 1.75×.
- **Resize caps affect sources differently:** 256 px leaves four fake generators unchanged; 128 px leaves BigGAN unchanged; 64 px changes everything.
- **The three noise strengths reuse one noise draw per image** (scaled), so they are not independent samples.
- **Scope:** one dataset, one checkpoint, one run of point estimates without confidence intervals, and synthetic degradations only. This doesn't establish general robustness or real-world performance, and it measures sensitivity, not clean performance (reported separately above). Stage 2 perturbation testing was **not performed**; it is outside this release's agreed evaluation scope.

## Stage 2 — X-AIGD evidence detection

UID-grouped split: 780 training, 138 internal validation from 918 labelled training images. Separate labelled-test pool: 2,419; some labelled-test results were inspected during development.

| Model / selection | Global spatial AP | Present-artifact AP | Pointing accuracy | Artifact macro F1 | All-map IoU @ 0.10 |
|---|---:|---:|---:|---:|---:|
| Original BCE (best val loss, epoch 13) | 0.0914 | 0.2508 | 0.3053 | 0.4322 | 0.0834 |
| Conv decoder (best val loss, epoch 11) | 0.1953 | 0.2818 | 0.2214 | 0.4168 | 0.1501 |
| Region-distribution (best val loss, epoch 11) | 0.1994 | 0.3367 | 0.3244 | 0.4181 | 0.1435 |
| Region-distribution (best spatial AP, epoch 21) | 0.2257 | 0.3706 † | 0.4046 | 0.4449 | 0.1593 |

† **Present-artifact AP: historical record, not reproduced.** Re-running the deployed weights on 2026-12-09 reproduced every other recorded validation metric exactly, but a reconstruction of present-artifact AP gives 0.3666, not 0.3706. The original definition isn't in the repository. Because the weights are identical and the other metrics match, a definition difference is the likely reason, but that isn't proven. The recorded values in this table are kept unchanged; the metric isn't adjusted to match and shouldn't be used as a headline result. Artifact macro F1 in this table is at a fixed 0.5 threshold.

**Recorded relative gain:** selected region model spatial AP vs original BCE: **147.1%** (relative change on the recorded validation comparison, not a blind generalisation claim).

**Do not mix two metric families:** the training summaries report tuned macro F1 of 0.5073 (original), 0.5096 (conv), and 0.5124 (region best-loss). The checkpoint-comparison files instead give 0.4322, 0.4168 and 0.4181 (and 0.4449 for the best-spatial-AP region model). These results require their respective selection/threshold protocols to be reported separately; they are not contradictory raw measurements of the same declared protocol.

### Deployed region-aware checkpoint: per-category validation results

| Category | Positive images | Spatial AP | Present-artifact AP | Pointing accuracy | Artifact F1 |
|---|---:|---:|---:|---:|---:|
| Edge / shape | 91 | 0.3597 | 0.4181 | 0.4505 | 0.8454 |
| Texture | 43 | 0.0861 | 0.2786 | 0.3023 | 0.4200 |
| Colour | 7 | 0.0241 | 0.3983 | 0.2857 | 0.2222 |
| Symbol / text | 32 | 0.2330 | 0.4243 | 0.5312 | 0.7222 |
| Semantics | 67 | 0.1909 | 0.4018 | 0.4328 | 0.5873 |
| Commonsense | 13 | 0.0097 | 0.1778 | 0.1538 | 0.2222 |
| Physics | 9 | 0.0070 | 0.1643 | 0.2222 | 0.0952 |

**Deployed weights:** `checkpoints/deit_region_calibrated.pt` derive from the best-spatial-AP checkpoint at epoch **21**; category thresholds `[0.53, 0.16, 0.53, 0.82, 0.13, 0.57, 0.2]`, localisation threshold **0.14**. The 0.14 threshold was selected using the same internal validation split, with recorded all-map F1 ≈ **0.292** and IoU ≈ **0.171**; these are not independent test-set measures.

### Interpretation and limitations

- Stage 2 is a **multi-label** task; a selected top category can differ from a category annotated for the image. Reporting top-category match across a 7-image convenience sample is not a formal top-1 model accuracy.
- Severe rarity: positive support was only 7 for colour, 9 for physics and 13 for commonsense. Per-category metrics for these are unstable.
- Physics artifact classification F1 deteriorated to 0.0952 on the selected spatial checkpoint, despite a small spatial AP/pointing increase. Report this trade-off.
- Global spatial AP aggregates many background patches; present-artifact AP has a different denominator. Do not equate AP with accuracy.
- The displayed heatmap is at absolute probability scale, but visible region borders do not establish an actual defect or causally explain the Stage 1 decision.

### Deployed region model: clean validation and test evaluation — measured 2026-12-09

**This is a new measurement.** It followed [STAGE2_EVALUATION_PROTOCOL.md](STAGE2_EVALUATION_PROTOCOL.md), fixed before inference. Checkpoint `deit_region_calibrated.pt` (SHA-256 `e34135ce…`) with its stored thresholds unchanged; X-AIGD at the hash-verified revision `8f012bc35e4f`; CPU. Full tables: [outputs/stage2_clean_evaluation/](../outputs/stage2_clean_evaluation/README.md).

- **Validation reproduces the record exactly.** The original seed-42 UID-grouped split was rebuilt (780/138, category positives 91/43/7/32/67/13/9, no UID overlap). The training script's metrics for epoch 21 match exactly: global spatial AP 0.2257, pointing 0.4046, macro F1 at 0.5 0.4449, micro F1 at 0.5 0.6165, IoU and cell F1 at 0.5. The calibrated per-category F1 values and the pooled-cell metrics at 0.10 and 0.14 also match. One reconstructed metric, present-artifact AP, doesn't match (0.3666 vs the recorded 0.3706); its original definition isn't in the repository, so it is **not reproduced**, isn't adjusted, and isn't a headline result.
- **First test results for this checkpoint** (2,419 images; no earlier test result exists to compare against):

| | Validation (138, used for selection) | Test (2,419, inspected earlier in development) |
|---|---|---|
| Category macro F1 / micro F1 (deployed thresholds) | 0.514 / 0.646 | 0.382 / 0.542 |
| Category mAP macro (threshold-free) | 0.451 | 0.375 |
| Global spatial AP (14 × 14 grid) | 0.226 | 0.200 |
| Pointing accuracy | 0.405 | 0.352 |
| Mean per-map IoU @ 0.14 | 0.173 | 0.157 |

**Interpretation**
- **Test scores are lower than validation scores.** Classification falls more (macro F1 −0.13) than localisation (spatial AP −0.03, pointing −0.05). Two possible contributors weren't tested separately: the validation split selected the epoch and all thresholds, and the test set contains **8 of 13 generators never seen in train or validation**. This comparison doesn't establish the cause, and no significance test was done.
- **Some deployed thresholds make categories fire on most images.** At test time, Semantics (threshold 0.13) is predicted for 2,359 of 2,419 images (support 1,116) and Texture (0.16) for 2,041 (support 568). Recall is high but precision is low. Symbol / text (0.82) goes the other way: precision 0.69, recall 0.30. These thresholds were tuned on very few validation positives and aren't changed here.
- **Rare categories stay weak:** colour F1 0.11, commonsense 0.15, physics 0.16 on test, although test support (126–291) is far larger than in validation (7–13).
- **Category predictions and candidate regions are separate outputs.** The classification figures above are image-level category flags; the localisation figures measure a coarse candidate-region map.
- **Localisation is coarse candidate-region evidence.** On test, about a third of annotated maps (35 %) have their peak cell inside the annotation, and the average per-map IoU is 0.16 on a 14 × 14 grid. That isn't pixel-level localisation. A highlighted region also doesn't show why the Stage 1 detector reached its decision: the two models are separate.
- **Limits:** one dataset, one checkpoint, clean images only, point estimates without confidence intervals. The test split isn't untouched. Per-generator test results weren't pre-registered and aren't reported. **The Stage 2 clean evaluation is complete.** Stage 2 perturbation testing and confidence intervals were **not performed**; they are outside this release's agreed evaluation scope.

## Qwen VLM review — qualitative, not a validated score

| Case | CV observation | Qwen response | Human review |
|---|---|---|---|
| Sports poster (val 5) | Flagged symbol/text; selected top/bottom lettering patches | Inconsistent across prompt versions, occasionally denying text irregularity | Unreliable; lettering difficult to read, no proof of origin |
| Building (val 17) | Edge/shape candidate | Once confused red overlay with building colour; later claimed a Buddha statue was headless | Unsupported speculation; Qwen now receives an unaltered crop |
| Parrot user upload | Stage 1 AI score 0.6659; Stage 2 semantic 0.6548, 4 categories flagged, 2 regions | “The parrot's eye is not round.” | Visual support not established; true provenance unknown |
| 7-image category probe | Qwen invoked 5, skipped 2 because no threshold-supported region | Several generic descriptions; one possible flower-edge irregularity | Diagnostic convenience sample, not a faithful population-level measure |

**Recommendation for final report:** treat the Qwen component as an exploratory, unverified explanation generator; preserve the exact classifier verdict; include manual explanation-quality evaluation and representative failures. Longer text is not the same as faithfulness.

## Reproducibility / caveats that must remain in the final report

1. Stage 1 internal validation, official evaluation and withheld-generator subsets are distinct; label the split for each metric.
2. Stage 2 uses a UID-grouped 780/138 split, with validation reused for checkpoint selection/calibration.
3. The X-AIGD labelled-test data were inspected during development; do **not** describe them as untouched or blind test results.
4. Some stage2 model training-summary macro F1 values were tuned with thresholds and differ from checkpoint-comparison metrics. Report thresholding and model selection explicitly.
5. VLM qualitative results do not establish actual image provenance, and no aggregate independent VLM faithfulness score has been measured.
6. A genuine independent external validation is needed before claiming robust open-world AI detection.
7. Stage 1 robustness is a sensitivity evaluation on synthetic degradations with a format/size confound between real and fake images (see above). It is not evidence of real-world robustness, and it is reported separately from clean performance. Stage 2 perturbation testing and confidence intervals were not performed (outside this release's scope).
8. The Stage 2 test results (2026-12-09) are on a split inspected during earlier development; describe them as such, not as blind results. The validation split selected all Stage 2 thresholds. Stage 2 regions are candidate areas from a separate model, not explanations of Stage 1 decisions.
9. Present-artifact AP (recorded 0.3706) was not reproduced (reconstruction 0.3666, definition missing); don't use it as a headline metric.

## Authoritative source locations on AWS

- `outputs/stage1/*_full/summary.json`; `outputs/stage1_evaluation/*/per_generator_metrics.csv`
- `outputs/stage2/deit_forensics_full/summary.json`; `outputs/stage2/deit_spatial_decoder_full/summary.json`; `outputs/stage2/deit_region_full/summary.json`
- `outputs/stage2/region_checkpoint_comparison.json`, `region_per_category_validation.json`, `spatial_decoder_validation_comparison.json`, `region_threshold_calibration.json`
- `outputs/stage2/region_visual_qa_7_categories.png`; `outputs/vlm/step75_category_review/results.json`
- `checkpoints/deit_tiny_detector.pt`; `checkpoints/deit_region_calibrated.pt`

The paired `docs/experiment_results.json` and `evidence_uploaded_from_chat/` package allow reproduction of the *record* but do not replace raw SageMaker files or model binaries.

