# Stage 2 clean evaluation of the deployed region model (2026-12-09)

Protocol: [docs/STAGE2_EVALUATION_PROTOCOL.md](../../docs/STAGE2_EVALUATION_PROTOCOL.md) (`91c4774`, fixed before inference). Code: `2b37b18`. Checkpoint: `checkpoints/deit_region_calibrated.pt`, SHA-256 `e34135ce…dbc5fc`. Its stored thresholds are unchanged: categories `[0.53, 0.16, 0.53, 0.82, 0.13, 0.57, 0.20]`, localisation 0.14. Data: `Coxy7/X-AIGD` at `8f012bc35e4f`; both files re-hashed and matching. CPU, torch 2.2.2. Runtime: validation 44 s, test 128 s.

**Read with these caveats:**
- The **138 validation images selected the epoch and every threshold**.
- The **2,419 test images were inspected during earlier development** (with an earlier model), so they are **not an untouched test set**.
- These are the **first test results for this checkpoint**; there is no historical test baseline.
- Localisation is a **14 × 14 candidate-region grid**, not pixel-level forensic localisation, and it doesn't explain the Stage 1 detector's decision.

## Split verification ([split_verification.json](split_verification.json))
- **Counts:** 918 `labeled_train` images, reconstructed with the original code as 780 train / 138 validation; 2,419 test. All counts match.
- **Validation positives** per category (edge, texture, colour, symbol, semantics, commonsense, physics): 91, 43, 7, 32, 67, 13, 9, matching the record.
- **UID overlap** train/validation/test: 0. Inside each split, images share UIDs (several generators per UID: 86 unique UIDs in validation, 1,290 in test). Nothing was removed.
- **Generators:** validation has 5. Test has 13, of which **8 don't appear in train or validation**.
- **Images with no annotated category:** 13 in validation, 247 in test.

## Validation: comparison with the historical record for the same weights
**Verdict: EXACT** under the pre-registered criteria. Details in [run_record.json](run_record.json).
- **Primary:** global spatial AP 0.2257163 (difference −3.9e-8). Pointing accuracy 0.4045802, and macro F1 0.4449382, micro F1 0.6164875, IoU 0.0166858 and cell F1 0.0267392 at 0.5, are all identical.
- **Per category:** F1 at 0.5, spatial AP and pointing are identical to the record.
- **Secondary:** calibrated F1 at the deployed thresholds is identical to the calibration record.
- **Exploratory:** the reconstructed pooled-cell metrics at 0.10 and 0.14 are identical, which confirms that reconstruction. The reconstructed present-artifact AP (0.3666 vs 0.3706) does **not** match; the historical definition isn't in the repository.

## Results at the deployed thresholds

**Classification (image level, multi-label).** Macro is the unweighted mean over the 7 categories; micro pools all image–category decisions.

| Metric | Validation (138) | Test (2,419) | Test − validation |
|---|---|---|---|
| Macro precision / recall / F1 | 0.465 / 0.671 / 0.514 | 0.358 / 0.547 / 0.382 | −0.107 / −0.124 / −0.132 |
| Micro precision / recall / F1 | 0.520 / 0.855 / 0.646 | 0.424 / 0.751 / 0.542 | −0.096 / −0.104 / −0.105 |
| Support-weighted F1 | 0.682 | 0.573 | −0.109 |
| mAP macro / micro (threshold-free) | 0.451 / 0.680 | 0.375 / 0.600 | −0.076 / −0.080 |
| Exact-match accuracy / Hamming loss | 0.080 / 0.254 | 0.041 / 0.334 | −0.038 / +0.080 |

| Category (threshold) | Val support · predicted | Val P / R / F1 | Test support · predicted | Test P / R / F1 | Test AP |
|---|---|---|---|---|---|
| Edge / shape (0.53) | 91 · 99 | 0.818 / 0.890 / 0.853 | 1,608 · 1,886 | 0.745 / 0.874 / 0.805 | 0.845 |
| Texture (0.16) | 43 · 119 | 0.361 / 1.000 / 0.531 | 568 · 2,041 | 0.256 / 0.919 / 0.400 | 0.330 |
| Colour (0.53) | 7 · 10 | 0.200 / 0.286 / 0.235 | 126 · 199 | 0.090 / 0.143 / 0.111 | 0.077 |
| Symbol / text (0.82) | 32 · 25 | 0.960 / 0.750 / 0.842 | 563 · 247 | 0.692 / 0.304 / 0.422 | 0.567 |
| Semantics (0.13) | 67 · 132 | 0.500 / 0.985 / 0.663 | 1,116 · 2,359 | 0.467 / 0.987 / 0.634 | 0.559 |
| Commonsense (0.57) | 13 · 11 | 0.273 / 0.231 / 0.250 | 291 · 240 | 0.163 / 0.134 / 0.147 | 0.135 |
| Physics (0.20) | 9 · 35 | 0.143 / 0.556 / 0.227 | 181 · 915 | 0.093 / 0.470 / 0.155 | 0.114 |

**Localisation (14 × 14 grid).** Per-map metrics average over annotated (image, category) maps: 262 in validation, 4,453 in test.

| Metric | Validation | Test | Test − validation |
|---|---|---|---|
| Global spatial AP (all cells, threshold-free) | 0.226 | 0.200 | −0.026 |
| Pointing accuracy (peak cell inside annotation) | 0.405 | 0.352 | −0.052 |
| Mean IoU / cell precision / recall / F1 per map @ 0.14 | 0.173 / 0.325 / 0.332 / 0.252 | 0.157 / 0.270 / 0.332 / 0.231 | −0.016 / −0.055 / −0.000 / −0.020 |
| Pooled cells @ 0.14: precision / recall / F1 / IoU | 0.250 / 0.352 / 0.292 / 0.171 | 0.215 / 0.370 / 0.272 / 0.158 | −0.034 / +0.019 / −0.020 / −0.013 |
| Share of cells predicted / annotated | 0.069 / 0.049 | 0.066 / 0.038 | |

Figures are rounded once from the JSON (corrected 2026-12-09: five values in an earlier version of this table were rounded twice, e.g. validation macro F1 0.51450 shown as 0.515). Per-category localisation: `project_metrics.per_category` in each `final_evidence_evaluation.json`. No metric was undefined in either split. Per-image predictions are kept outside Git.
