# Data

The final training code uses the two finalized **ClearML Dataset** versions created for this project.

- Tiny-GenImage v1.0: `fa50f8f521e84d869134e01276c31843`
- X-AIGD-Labeled v1.0: `e89e43f6109e4020aac0952af699531b`

The training scripts call `Dataset.get(dataset_id=...)` and use `get_local_copy()` so AWS training uses the exact immutable dataset versions that were inspected before training.

The ClearML datasets contain original parquet shards only. `datasets.load_dataset("parquet", ...)` creates its own local Arrow cache when training starts, so allow sufficient disk space on AWS.

Do not commit downloaded datasets, ClearML cache directories, or credentials to Git.

---

## Provenance record (updated 2026-12-09)

**Evidence levels used below**
- **Owner statement:** supplied by the project owner on 2026-12-09, who did this project work alone. It is recorded as given and **not yet independently verified** as the historical download revision.
- **Project record:** stated in a repository file, checkpoint metadata or run summary (cited).
- **Current upstream:** what the upstream repository shows *today*, from the Hugging Face Hub API on 2026-12-09. This is **not** proof of what was downloaded.
- **Missing:** no evidence yet; the source that can supply it is named.

**ClearML status:** **not yet queried.** This Mac has no ClearML configuration (`~/clearml.conf` absent, no `CLEARML_*` variables). Note that `scripts/verify_clearml_datasets.py` is **not** read-only: it calls `get_local_copy()` and downloads every shard of both datasets. Use the metadata-only `scripts/inspect_clearml_provenance.py` instead (no data download, no writes, secrets redacted).

### Tiny-GenImage v1.0 (ClearML `fa50f8f521e84d869134e01276c31843`)

| Field | Evidence |
|---|---|
| Source (owner statement) | Downloaded by the owner from **https://huggingface.co/datasets/TheKernel01/Tiny-GenImage** and uploaded to the ClearML project **"Evidence-Based AI Image Forensics"** as this version |
| Source (project record) | "Training therefore does **not** redownload the source datasets from Hugging Face" (`docs/research/handover/TRAINING_SKELETON_README.md`); no repository named. Git history holds no download or upload script |
| Historical revision | **Missing.** No download date, Hub commit or file hashes are recorded in the project. **Supporting, not conclusive:** `scripts/verify_clearml_datasets.py` expects 14 `train-*` + 4 `validation-*` parquet shards. Upstream only had that layout from commit `6fe130484ab9` (2026-04-03 08:29 UTC) onwards (before that, 7 + 2 shards), consistent with a download after that time unless the files were re-sharded |
| Current upstream (2026-12-09) | Head `89c4fe9efd0ebc7ce5c7641ef57d578ccd639c69` (2026-04-03 11:01 UTC); public, not gated; 18 parquet files, 8.359 GB; card splits `train` 28,000 / `validation` 7,000; features `image`, `label`, `generator`. Data files unchanged since `6fe130484ab9`. Per-revision file SHA-256s: [provenance/huggingface_revisions.json](provenance/huggingface_revisions.json) |
| Contents (project record) | 28,000 `train` + 7,000 `validation`; generator IDs Real 0, ADM 1, BigGAN 2, GLIDE 3, Midjourney 4, SD14 5, SD15 6, VQDM 7, Wukong 8 (`outputs/stage1_evaluation/deit_tiny/final_evaluation.json`), the same mapping as the current card. Matching names and counts do **not** prove identical files |
| Project transformations | Midjourney and Wukong fakes held out of Stage 1 training; internal split stratified by label + generator, seed 42: **21,600 train / 2,400 internal validation** (`outputs/stage1/deit_tiny_full/summary.json`). Training: resize 256, RandomResizedCrop 224 (scale 0.90–1.0), horizontal flip, ImageNet normalisation; evaluation: resize 224 + normalisation (`src/datasets/tiny_genimage.py`). No file-level modification of the shards is recorded |
| Role | **Training** (Stage 1), **model selection and threshold** (internal validation: best epoch 2, threshold 0.514108), **testing** (official 7,000 `validation` split, used only after selection: AUROC 0.9458; held-out generators 0.8740) |
| Licence evidence | **Current upstream:** card `license: cc-by-nc-sa-4.0`. **History:** the card had **no licence field** at its first data upload (`ac112edf1dc5`, 2026-04-01) and in `3a8468160e7c`; `cc-by-nc-sa-4.0` appears from `694d6328fef1` (2026-04-02 16:20 UTC), so every revision with the 14 + 4 layout carries it. The card names an upstream original, Kaggle `yangsangtai/tiny-genimage`, whose terms have **not** been checked. The card doesn't name the source of the "Real" images |
| Still missing, and who can supply it | ClearML file manifest and SHA-256s, creation date and any stored source note: **the owner's ClearML workspace** (`scripts/inspect_clearml_provenance.py`). The Kaggle original's terms and the real-image source: **the Kaggle/Hugging Face maintainers** |

### X-AIGD-Labeled v1.0 (ClearML `e89e43f6109e4020aac0952af699531b`)

| Field | Evidence |
|---|---|
| Source (owner statement) | Downloaded by the owner from **https://huggingface.co/datasets/Coxy7/X-AIGD** (labelled splits only) and uploaded to the ClearML project **"Evidence-Based AI Image Forensics"** as this version |
| Source (project record) | Same handover note (Hugging Face, unnamed); the code avoids the "X-AIGD unlabeled splits" |
| Historical revision | **Missing.** Upstream has two labelled-data states: commits up to `545a11bf3255` (2026-02-08 → 2026-03-11), and from `8f012bc35e4f` (2026-03-12) onwards. The card says the 2026-03-12 change replaced `labeled_test` images "with generator `SD_3.5L-raw`" that "were mismatched with the labels". **Which state the ClearML version holds matters for any `labeled_test` result** and can only be settled with the ClearML SHA-256s |
| Current upstream (2026-12-09) | Head `92180f32030507ab54a40d6f1b88f39d6cec8178` (2026-03-16 12:24 UTC); public, not gated. `labeled_train` 918 (1 file, 1.229 GB), `labeled_test` 2,419 (1 file, 3.488 GB); also `unlabeled_train`/`unlabeled_test` (~69.8 GB, not used). Features include `image`, `generator`, `uid`, `labels`, prompts and generation parameters |
| Contents (project record) | 918 `labeled_train` + 2,419 `labeled_test`; fields used `image`, `labels`, `uid`, `generator` (`src/datasets/xaigd.py`). The labelled splits contain **AI-generated images only**; the card says the real images are not hosted "due to third-party license restrictions" |
| Project transformations | Labels mapped to 7 artifact categories (unknown labels ignored); polygons rasterised to masks, then pooled to 14 × 14; deterministic resize 224 + normalisation. UID-grouped split, seed 42: **780 train / 138 internal validation** |
| Role | **Training** (Stage 2), **model selection and calibration** (138 internal-validation images: epoch 21, artifact thresholds, localisation 0.14), **testing:** `labeled_test` was evaluated only for an earlier model (`deit_forensics.pt`; results inspected during development). **No `labeled_test` result exists for the deployed `deit_region_calibrated.pt`** |
| Licence evidence | **Current upstream:** card `license: cc-by-4.0` and "The dataset is released under the CC BY 4.0 license." The `license: cc-by-4.0` field is present in **every** upstream revision. The citation is the ICLR 2026 paper (arXiv 2601.19430). Real images (SA-1B, MSCOCO, LAION-2B-en-aesthetic, CC3M) have their own terms and **aren't used** by the labelled splits |
| Still missing, and who can supply it | ClearML manifest, SHA-256s and creation date: **the owner's ClearML workspace**. The terms of the generators' outputs: **the X-AIGD authors / generator providers** |

### Pretrained ImageNet backbone

| Field | Evidence |
|---|---|
| Source (project record) | `timm.create_model("deit_tiny_patch16_224.fb_in1k", pretrained=True)` (`src/models/stage1_classifiers.py`); `pretrained: True` in `deit_tiny_detector.pt`; timm `1.0.3` |
| Historical revision | **Missing** (Hub file revision used on SageMaker not recorded) |
| Transformations / role | Initialisation; fine-tuned in Stage 1 (lr 3e-5, wd 0.01). Stage 2 starts from the Stage 1 checkpoint (`pretrained=False`), so the ImageNet-derived weights are in both deployed models |
| Licence evidence | **Current upstream:** model card tagged `apache-2.0`, "Trained on ImageNet-1k by paper authors". ImageNet's own terms are separate and unresolved |

### Project checkpoints (deployed)

| Checkpoint | Trained on | Selected on | Initialised from |
|---|---|---|---|
| `checkpoints/deit_tiny_detector.pt` | Tiny-GenImage `train` minus held-out generators (21,600) | internal validation (2,400); seed 42 | `deit_tiny_patch16_224.fb_in1k` |
| `checkpoints/deit_region_calibrated.pt` | X-AIGD `labeled_train` (780) | internal validation (138); seed 42 | `deit_tiny_detector.pt` |

## Dataset-derived images committed to this repository

**55 image files** under `outputs/` (plus result-view screenshots under `docs/screenshots/`) derive from **16 distinct source images**. Pixel comparison found 8 groups of byte-identical duplicates. No image carries an attribution or licence notice; the README's "Credits and licence" section names the datasets generally.

| Source image | `validation_index` (X-AIGD 138-image internal-validation split, seed 42) | Committed files |
|---|---|---|
| A | 0 | `outputs/vlm/step75_category_review/image_0_original.png`, `image_0_overlay.png`; `outputs/vlm/step78_live_crops/image_0_original.png`, `image_0_overlay.png`; `outputs/vlm/step71_live/missing_evidence_original.png`, `missing_evidence_evidence.png`; `outputs/improvement/step94b/sample_01.png` |
| B | 1 | `outputs/vlm/step75_category_review/image_1_original.png`, `image_1_overlay.png` |
| C | 3 | `outputs/vlm/step75_category_review/image_3_original.png`, `image_3_overlay.png` |
| D | 5 | `outputs/vlm/step75_category_review/image_5_original.png`, `image_5_overlay.png`; `outputs/vlm/first_explanation/original.png`, `evidence_overlay.png`; `outputs/vlm/step71_live/text_evidence_original.png`, `text_evidence_evidence.png`; `outputs/vlm/step74_crops/original.png`, `evidence_crop_1.png`, `evidence_crop_2.png` |
| E | 10 | `outputs/vlm/step75_category_review/image_10_original.png`, `image_10_overlay.png` |
| F | 17 | `outputs/vlm/step75_category_review/image_17_original.png`, `image_17_overlay.png`; `outputs/vlm/step78_live_crops/image_17_original.png`, `image_17_overlay.png`, `image_17_unaltered_crop.png`; `outputs/vlm/step76_no_red_overlay/original.png`, `unaltered_crop.png`; `outputs/vlm/step77_integration/image17_unaltered_crop.png` |
| G | 25 | `outputs/vlm/step75_category_review/image_25_original.png`, `image_25_overlay.png` |
| H–P | 15, 30, 45, 60, 76, 91, 106, 121, 137 | `outputs/improvement/step94b/sample_02.png` … `sample_10.png` and `sample_0{2..9}_crop.png` (indices from `outputs/improvement/step94b/audit_results.json`) |
| Composites | several of the above | `outputs/vlm/step75_category_review/category_collage.png`, `outputs/vlm/step73_evidence_region_inspection.png`, `outputs/stage2/region_visual_qa_7_categories.png`, `outputs/qa/xaigd_ground_truth_overlay.png`, `outputs/qa/stage2_predicted_evidence_comparison.png`, `outputs/qa/stage2_evidence_absolute_scale_verified.png` |
| Screenshots | F (and A in the stale-response pair) | `docs/screenshots/after/{desktop-result,desktop-dark,compare,stale-response-fixed}.png`, `docs/screenshots/before/{desktop-result,stale-response-bug}.png`. The empty-state and mobile screenshots show no dataset image |

**Source evidence:** `outputs/vlm/step75_category_review/results.json` and `outputs/improvement/step94b/audit_results.json` record a `validation_index` (0–137, matching the 138-image X-AIGD internal-validation split) and, for step 75, an `annotated_category` from the X-AIGD-derived categories. **Not recorded:** each image's X-AIGD `uid` and `generator`. They can be recovered by re-creating the seed-42 UID split from the ClearML version (or the matching upstream revision). The identification as X-AIGD images is therefore **strongly indicated, not proven**. Nothing was removed, replaced or added in this step.

## What a robustness evaluation will need to download

Nothing is downloaded yet. The only local Hugging Face cache content is ~164 KB of dataset-card files fetched for this audit.

| Need | Source | Size |
|---|---|---|
| Stage 1 test split (Tiny-GenImage `validation`, 7,000) | ClearML version `fa50f8f5…`, or the upstream revision proven to match | upstream `validation` shards **1.736 GB** (4 files). The ClearML version's size is unknown until queried; the whole version is ~8.36 GB if it matches upstream, and `get_local_copy()` fetches all of it |
| Stage 2 internal validation (138, from X-AIGD `labeled_train`) | ClearML version `e89e43f6…` | upstream `labeled_train` **1.229 GB**; the ClearML version (both labelled splits) is ~4.72 GB if it matches upstream |
| Optional Stage 2 `labeled_test` (2,419) | same | upstream **3.488 GB**; pick the revision that matches ClearML |
| Disk | — | the parquet files plus the `datasets` Arrow cache, roughly 2× the parquet size. This Mac has ~117 GiB free |

## Open provenance questions

1. **ClearML records** (creation dates, parents, file manifest and SHA-256s, any stored source note): run `scripts/inspect_clearml_provenance.py` once ClearML is configured. Compare the SHA-256s with [provenance/huggingface_revisions.json](provenance/huggingface_revisions.json). Only identical hashes show which upstream revision was uploaded.
2. If the hashes don't match any upstream state (e.g. re-sharded or re-encoded files): the **owner's own download notes** or the upload task's code, if ClearML stored it.
3. Terms of the Kaggle original of Tiny-GenImage and of its "Real" images: **the Kaggle / Hugging Face maintainers**.
4. Terms for generator outputs in both datasets: **the dataset authors and generator providers**.
5. `uid` and `generator` of each committed image: re-create the seed-42 split from the ClearML version.
6. Whether a `labeled_test` evaluation of the deployed region model exists in ClearML: **the owner's ClearML workspace**.
