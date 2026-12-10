# Model card: Stage 1 AI-generated image detector

**Status:** research prototype, deployed in the TraceLens demo. Last reviewed 2026-12-09. This card only records what the repository evidences. It doesn't grant any licence (see [LICENSING.md](LICENSING.md)).

## Identity

| Field | Value |
|---|---|
| File | `checkpoints/deit_tiny_detector.pt` (tracked in Git; blob `f8ff37ee…`) |
| SHA-256 | `40a30bf116466afcd6a402e2d51b61607f69f811fa46b351bfe6459082858127` |
| Stored metadata | `model_type` `deit_tiny`, `best_epoch` 2, `seed` 42, `image_size` 224, `pretrained` True, `learning_rate` 3e-5, `weight_decay` 0.01, `dataset_id` `fa50f8f521e84d869134e01276c31843`, `holdout_generators` [Midjourney, Wukong], `decision_threshold` 0.5141081809997559, `val_metrics` |
| Loading | `torch.load(weights_only=True)`, `load_state_dict(strict=True)` (`server/config.py`, `src/inference/pipeline.py`) |
| Author | Trained by the repository owner, who did this project work alone (UTS 32040 Industry Project, 2026). Legal ownership and reuse terms are open ([LICENSING.md](LICENSING.md)) |

## Architecture and lineage

- **Architecture:** timm DeiT-Tiny (`deit_tiny_patch16_224`): a 12-block ViT with 192-dimensional embeddings and 16 × 16 patches, plus a 2-class head. It has 5,524,802 parameters, all trainable (`outputs/stage1/deit_tiny_full/summary.json`).
- **Initialisation:** `timm.create_model("deit_tiny_patch16_224.fb_in1k", pretrained=True)`, ImageNet-1k weights (`src/models/stage1_classifiers.py`, timm 1.0.3).
  - The Hub revision of those weights used on SageMaker isn't recorded.
  - Their current model card states `apache-2.0` (revision `80e968688553`, checked 2026-12-09).
- **Training (recorded protocol):** `docs/research/handover/TRAINING_SKELETON_README.md` §3.
  - AdamW, learning rate 3e-5, weight decay 0.01, batch 32, at most 15 epochs with early-stopping patience 4.
  - 10 % warm-up then cosine decay, AMP on CUDA, gradient clip 1.0.
  - The checkpoint records lr, weight decay and seed. The exact command line of the SageMaker run isn't in the repository.
- **Architecture choice:** four detectors were trained under the same protocol: ResNet18, EfficientNet-B0, MobileNetV3-Large and DeiT-Tiny.
  - DeiT-Tiny had the highest internal-validation AUROC (0.9725) and was deployed.
  - The four detectors' results on the evaluation split below were also recorded before deployment. The repository doesn't record whether those results influenced the choice.
- **Descendant:** the Stage 2 region model starts from these weights ([MODEL_CARD_STAGE2.md](MODEL_CARD_STAGE2.md)).

## Data and split roles

Source: Tiny-GenImage (`TheKernel01/Tiny-GenImage`, via ClearML version `fa50f8f5…`). Its file hashes match the upstream data state from commit `6fe130484ab9`, also present at `89c4fe9efd0e`. Details: [data/README.md](../data/README.md).

| Role | Data | Size |
|---|---|---|
| Training | Official `train` split minus Midjourney (ID 4) and Wukong (ID 8) fakes; internal split stratified by label + generator, seed 42 | 21,600 |
| Model selection and threshold | Internal validation from the same filtered `train` split | 2,400 (1,000 fake, 1,400 real) |
| Evaluation | Official `validation` split, used after selection | 7,000: 3,500 real; 500 each from ADM, BigGAN, GLIDE, Midjourney, SD15, VQDM, Wukong; **SD14 has no validation images** |

"Held-out" means Midjourney and Wukong. Their images weren't used in training. The 3,500 real images are shared by the overall, seen and held-out subsets.

## Preprocessing and decision rule

- **Inference:** decode to RGB, `Resize((224, 224))` (aspect ratio not preserved), `ToTensor`, ImageNet mean/std normalisation.
- **Training augmentation:** resize 256, `RandomResizedCrop` 224 (scale 0.90–1.0), horizontal flip.
- **Output:** softmax score for the "AI-generated" class.
  - Flagged as AI-generated when the score is ≥ **0.5141081809997559**.
  - The threshold was chosen on the 2,400-image internal validation split and is stored in the checkpoint. The demo shows it as 0.514108.
- **Scores aren't calibrated probabilities** of an image's origin.

## Measured results

Figures are rounded once, to the decimals shown, from the full-precision values in the cited result files.

### Clean data

| Split | AUROC | Accuracy | Recall (fake) | Real-image FPR | Source |
|---|---:|---:|---:|---:|---|
| Internal validation (selection; optimistic) | 0.9725 | 0.9187 | 0.909 | 7.4 % | checkpoint `val_metrics`, `outputs/stage1/deit_tiny_full/summary.json` |
| Evaluation, overall (7,000) | 0.9458 | 0.8766 | 0.832 | 7.9 % | `outputs/stage1_evaluation/deit_tiny/final_evaluation.json`; reproduced on CPU 2026-12-09 ([outputs/baseline_reproduction/](../outputs/baseline_reproduction/README.md)) |
| Evaluation, seen generators (6,000) | 0.9745 | 0.9163 | 0.910 | 7.9 % | same |
| Evaluation, held-out generators (4,500) | 0.8740 | 0.8580 | 0.638 | 7.9 % | same |

Per-generator detection rates at the threshold:

| ADM | BigGAN | GLIDE | SD15 | VQDM | Midjourney (held out) | Wukong (held out) |
|---:|---:|---:|---:|---:|---:|---:|
| 98.8 % | 97.2 % | 99.0 % | 82.2 % | 77.8 % | 56.0 % | 71.6 % |

### Perturbation sensitivity (separate from clean performance)

Measured on 2026-12-09 with the protocol fixed beforehand ([ROBUSTNESS_PROTOCOL.md](ROBUSTNESS_PROTOCOL.md)). It covers the same 7,000 images, one degradation at a time, with the threshold unchanged. It is a single run of point estimates without confidence intervals. Full tables: [outputs/robustness/stage1/summary.md](../outputs/robustness/stage1/summary.md).

| Condition | Overall AUROC | Held-out AUROC | Real-image FPR |
|---|---:|---:|---:|
| Clean | 0.946 | 0.874 | 7.9 % |
| JPEG q90 / q70 / q50 | 0.843 / 0.749 / 0.692 | 0.803 / 0.771 / 0.737 | 8.1 / 5.7 / 3.0 % |
| Longest edge 256 / 128 / 64 px | 0.954 / 0.751 / 0.709 | 0.890 / 0.683 / 0.619 | 5.4 / 84.1 / 96.8 % |
| Gaussian blur radius 0.5 / 1 / 2 | 0.953 / 0.950 / 0.747 | 0.893 / 0.867 / 0.438 | 5.7 / 10.9 / 90.9 % |
| Gaussian noise σ 0.01 / 0.03 / 0.05 | 0.933 / 0.882 / 0.839 | 0.868 / 0.710 / 0.627 | 6.4 / 7.9 / 12.8 % |
| Brightness ×0.7 / ×1.3 | 0.931 / 0.933 | 0.854 / 0.844 | 16.8 / 5.1 % |

Main observations:

- **JPEG recompression lowers scores for AI-generated images.** Recall falls from 83.2 % to 24.9 % at quality 50. BigGAN detection falls to 29.2 % already at quality 90.
- **Downscaling to ≤ 128 px or blur radius 2 makes most real photos score as AI-generated.**
- **Noise hurts the held-out generators most.** Midjourney detection is 11.2 % at σ 0.05.

In this dataset, real images are ~500 px JPEGs, while the fakes are PNGs at fixed per-generator sizes. Part of the detector's signal may therefore be format, compression or size cues. These results neither prove nor exclude that.

## Intended experimental use

- A research demonstration of AI-generated-image detection on images similar to Tiny-GenImage.
- Its output is shown in the TraceLens UI beside, and separate from, the Stage 2 evidence model.
- Suitable for studying detector behaviour, failure modes and sensitivity. Not for decisions about real people, content or provenance.

## Failure modes and unsupported uses

- **Unsupported:** forensic certification, legal or journalistic proof of origin, content moderation or account enforcement, and any use treating the score as a probability or the verdict as ground truth.
- **Known failure modes:**
  - Recompressed AI images are missed.
  - Small, downscaled or blurred real photos are flagged.
  - Brightness changes shift the false-positive rate.
  - Detection is weaker on unseen generators (Midjourney 56 % on clean images).
  - Images unlike the training distribution (screenshots, edited photos, newer generators, non-photographic content) are untested.
- **Not established:** calibration, real-world or social-media robustness, fairness across image content, or generalisation beyond the two held-out generators. No independent external validation has been done.

## Reproduction

Clean evaluation, as run on 2026-12-09. Data: the four `validation-*.parquet` shards from `TheKernel01/Tiny-GenImage` at `6fe130484ab9…`, hash-checked against [data/provenance/](../data/provenance/).

```bash
HF_DATASETS_CACHE=~/tracelens-eval/hf-datasets-cache HF_HUB_OFFLINE=1 HF_DATASETS_OFFLINE=1 \
~/tracelens-eval/venv/bin/python -m src.evaluation.evaluate_detector --model deit_tiny \
  --checkpoint checkpoints/deit_tiny_detector.pt \
  --dataset-local-dir ~/tracelens-eval/data/tiny_genimage_6fe130484ab9 \
  --hf-cache-dir ~/tracelens-eval/hf-datasets-cache --batch-size 64 --num-workers 4 \
  --results-dir <new empty directory>
```

- **Perturbation conditions:** add `--seed 42 --perturbation <spec>`, with the specs in `PROTOCOL_CONDITIONS` (`src/evaluation/perturbations.py`). The evaluator refuses to overwrite existing results.
- **Environment constraints:**
  - The 2026-12-09 runs used Python 3.12.7, torch 2.2.2 and torchvision 0.17.2 on CPU, with timm 1.0.3 and datasets 4.2.0, in a separate venv. PyTorch has no Intel-Mac builds after 2.2.2.
  - `requirements.txt` pins torch 2.8.0 and was not changed.
  - The deployed image uses `requirements-docker.txt`.
  - CPU inference matches the saved GPU outputs within 1e-3 on the two regression images.
- **Not reproduced here:** training. It ran on AWS SageMaker GPU, and the run's full command isn't recorded.
