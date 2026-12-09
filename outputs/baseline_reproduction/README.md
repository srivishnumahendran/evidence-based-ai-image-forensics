# Stage 1 clean-baseline reproduction (2026-12-09)

**Result: reproduced (EXACT tier of the criteria fixed before inference).** The deployed detector, re-run on CPU on hash-verified Tiny-GenImage validation data, gives the same confusion matrices as the historical SageMaker evaluation for the overall, seen and held-out subsets. AUROC differs only at the 7th decimal place.

| Metric (threshold 0.5141081809997559, unchanged) | Historical | Reproduced | Difference |
|---|---|---|---|
| Overall AUROC (7,000) | 0.9457857142857143 | 0.9457855918367346 | −1.2 × 10⁻⁷ |
| Overall accuracy | 0.8765714285714286 | 0.8765714285714286 | 0 |
| Held-out-generator AUROC (4,500: 3,500 real + Midjourney and Wukong) | 0.8740125714285716 | 0.8740117142857143 | −8.6 × 10⁻⁷ |
| Seen-generator AUROC (6,000) | 0.9744949714285714 | 0.9744951428571429 | +1.7 × 10⁻⁷ |
| Overall confusion matrix (TN, FP, FN, TP) | 3223, 277, 587, 2913 | 3223, 277, 587, 2913 | identical |

- **Data:** `TheKernel01/Tiny-GenImage` at commit `6fe130484ab982d389a3b3094be38111757ecba3`, the four `validation-*.parquet` files only (1.736 GB). The SHA-256 of each was recomputed after download and equals the ClearML and Hugging Face manifests ([data/provenance/](../../data/provenance/)). 3,500 real and 3,500 fake images: 500 each from ADM, BigGAN, GLIDE, Midjourney, SD15, VQDM and Wukong. SD14 has no validation images.
- **Checkpoint:** `checkpoints/deit_tiny_detector.pt`, SHA-256 `40a30bf116466afcd6a402e2d51b61607f69f811fa46b351bfe6459082858127`, unchanged.
- **Environment:** Python 3.12.7, torch 2.2.2 (CPU), torchvision 0.17.2, timm 1.0.3, datasets 4.2.0, in a separate venv outside the repository. requirements.txt pins torch 2.8.0, which has no Intel-Mac build.
- **Runtime:** 131 s wall time on an Intel Core i9-8950HK.

## Files

- [comparison_criteria.json](comparison_criteria.json): the pass criteria, written before inference.
- [reproduction_record.json](reproduction_record.json): command, environment, dataset revision and hashes, checkpoint hash, counts and deltas.
- [deit_tiny/final_evaluation.json](deit_tiny/final_evaluation.json) and [deit_tiny/per_generator_metrics.csv](deit_tiny/per_generator_metrics.csv): written by `src/evaluation/evaluate_detector.py`. The local checkpoint and data paths were shortened after the run; no metric was edited.

The historical results in `outputs/stage1_evaluation/` are unchanged. No dataset files or caches are in the repository.
