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
- **Owner statement:** supplied by the project owner on 2026-12-09, who did this project work alone. It is recorded as given. The hash comparison below confirms that the project's files are byte-identical to a data state of the named upstream repositories; it can't confirm the exact commit or the download date.
- **Project record:** stated in a repository file, checkpoint metadata or run summary (cited).
- **Current upstream:** what the upstream repository shows *today*, from the Hugging Face Hub API on 2026-12-09. This is **not** proof of what was downloaded.
- **Card at matched revision:** the upstream dataset or model card file read at the specific commit(s) whose data files match the project's copy (2026-12-09, anonymous Hub API). None of these repositories contains a `LICENSE` or `NOTICE` file; the card is the only licence evidence.
- **Missing:** no evidence yet; the source that can supply it is named.

- **ClearML record:** read from the owner's ClearML workspace on 2026-12-09 with `scripts/inspect_clearml_provenance.py` (metadata only).

**ClearML status: queried, read-only (2026-12-09).** `Dataset.get()` fetched each version's task record and its small `state` manifest (about 12 KB in total). No dataset content was downloaded and no ClearML object was created or changed. The sanitised result, without credentials or storage URLs, is [provenance/clearml_datasets.json](provenance/clearml_datasets.json). Note that `scripts/verify_clearml_datasets.py` is **not** read-only: it calls `get_local_copy()` and downloads every chunk of both versions.

**How the revisions were matched (no download needed):** ClearML stores a whole-file SHA-256 for every file, computed from the local file at upload time. The Hugging Face Hub stores a whole-file SHA-256 for every LFS file (the `lfs.sha256` field). Both are metadata, so they were compared directly: every file of both ClearML versions has the same SHA-256 and size as one upstream data state (below).

**What these hashes can't show (would need a download):**
- That the stored ClearML zip chunks still contain those bytes (storage integrity). That needs downloading and re-hashing the chunks (~8.34 GB + ~4.71 GB).
- Row- and image-level content (counts, labels, `uid`s). Only the file-level hashes were compared.
- **Which exact upstream commit** was downloaded, where several commits hold identical data files (2 for Tiny-GenImage, 4 for X-AIGD). Downloading wouldn't settle this either: the files are byte-identical. The licence field is the same across each set.
- The download date and the command or URL used. ClearML stores neither (see "Still missing").
- The Hub's LFS hashes are taken as reported by the Hub API; they weren't recomputed.

### Tiny-GenImage v1.0 (ClearML `fa50f8f521e84d869134e01276c31843`)

| Field | Evidence |
|---|---|
| Source (owner statement) | Downloaded by the owner from **https://huggingface.co/datasets/TheKernel01/Tiny-GenImage** and uploaded to the ClearML project **"Evidence-Based AI Image Forensics"** as this version |
| Source (project record) | "Training therefore does **not** redownload the source datasets from Hugging Face" (`docs/research/handover/TRAINING_SKELETON_README.md`); no repository named. Git history holds no download or upload script |
| ClearML record | Name `Tiny-GenImage`, project `Evidence-Based AI Image Forensics/Datasets`, version `1.0`, status completed, no parents, no external links. Created 2026-09-19 03:26:52 UTC, completed 03:34:46 UTC. Comment: "Tiny-GenImage Stage-1 dataset containing only the official train and validation parquet shards." Uploaded by `register_dataset.py` (no Git repository recorded) with `add_files` from `/home/sagemaker-user/ai_image_forensics/downloads/tiny_genimage/data/`. **18 files** (14 `train-*` + 4 `validation-*` parquet), 8,359,198,723 bytes, stored as 9 zip chunks (8.34 GB) |
| Historical revision | **Upstream data state from commit `6fe130484ab9` (2026-04-03 08:29 UTC), verified by hash:** all 18 ClearML SHA-256s and sizes equal the Hub LFS SHA-256s at that commit. Two upstream commits hold these exact files: `6fe130484ab9` and the current head `89c4fe9efd0e` (2026-04-03 11:01 UTC); which of the two was downloaded can't be told apart. **No match** with the earlier 7 + 2 shard state. Download date: not recorded; between 2026-04-03 08:29 UTC and the ClearML upload on 2026-09-19 |
| Current upstream (2026-12-09) | Head `89c4fe9efd0ebc7ce5c7641ef57d578ccd639c69` (2026-04-03 11:01 UTC); public, not gated; 18 parquet files, 8.359 GB; card splits `train` 28,000 / `validation` 7,000; features `image`, `label`, `generator`. Data files unchanged since `6fe130484ab9`. Per-revision file SHA-256s: [provenance/huggingface_revisions.json](provenance/huggingface_revisions.json) |
| Contents (project record) | 28,000 `train` + 7,000 `validation`; generator IDs Real 0, ADM 1, BigGAN 2, GLIDE 3, Midjourney 4, SD14 5, SD15 6, VQDM 7, Wukong 8 (`outputs/stage1_evaluation/deit_tiny/final_evaluation.json`), the same mapping as the current card. Matching names and counts do **not** prove identical files |
| Project transformations | Midjourney and Wukong fakes held out of Stage 1 training; internal split stratified by label + generator, seed 42: **21,600 train / 2,400 internal validation** (`outputs/stage1/deit_tiny_full/summary.json`). Training: resize 256, RandomResizedCrop 224 (scale 0.90–1.0), horizontal flip, ImageNet normalisation; evaluation: resize 224 + normalisation (`src/datasets/tiny_genimage.py`). No file-level modification of the shards is recorded |
| Role | **Training** (Stage 1), **model selection and threshold** (internal validation: best epoch 2, threshold 0.514108), **testing** (official 7,000 `validation` split, used only after selection: AUROC 0.9458; held-out generators 0.8740) |
| Licence evidence | **Card at matched revision:** `license: cc-by-nc-sa-4.0` in the card at both `6fe130484ab9` and `89c4fe9efd0e` (the two cards differ only by an added `language: en`); no `LICENSE` file. **History:** the card had **no licence field** at its first data upload (`ac112edf1dc5`, 2026-04-01) and in `3a8468160e7c`; `cc-by-nc-sa-4.0` appears from `694d6328fef1` (2026-04-02 16:20 UTC), so every revision with the 14 + 4 layout carries it. The card's "Sources" section names the original: Kaggle `yangsangtai/tiny-genimage`, whose terms have **not** been checked. The card doesn't name the source of the "Real" images. A CC BY-NC-SA statement on the data is not taken to decide the terms of weights trained on it (see [docs/LICENSING.md](../docs/LICENSING.md)) |
| Still missing, and who can supply it | The download command, URL and date: ClearML doesn't store them, so only **the owner's own notes or SageMaker history** can. The Kaggle original's terms and the real-image source: **the Kaggle/Hugging Face maintainers** |

### X-AIGD-Labeled v1.0 (ClearML `e89e43f6109e4020aac0952af699531b`)

| Field | Evidence |
|---|---|
| Source (owner statement) | Downloaded by the owner from **https://huggingface.co/datasets/Coxy7/X-AIGD** (labelled splits only) and uploaded to the ClearML project **"Evidence-Based AI Image Forensics"** as this version |
| Source (project record) | Same handover note (Hugging Face, unnamed); the code avoids the "X-AIGD unlabeled splits" |
| ClearML record | Name `X-AIGD-Labeled`, same project, version `1.0`, completed, no parents, no external links. Created 2026-09-19 03:35:09 UTC, completed 03:43:52 UTC. Comment: "X-AIGD annotated subset for Stage-2 artifact classification and localisation. Contains labeled_train and labeled_test only." Uploaded by `register_dataset.py` from `/home/sagemaker-user/ai_image_forensics/downloads/xaigd_labeled/data/`. **2 files:** `labeled_train-00000-of-00001.parquet` 1,228,506,864 bytes, `labeled_test-00000-of-00001.parquet` 3,488,049,189 bytes; 2 zip chunks (4.71 GB) |
| Historical revision | **Upstream data state from commit `8f012bc35e4f` (2026-03-12 11:13 UTC), the corrected labelled data, verified by hash:** both ClearML SHA-256s and sizes equal the Hub LFS SHA-256s at that commit. Four upstream commits hold these exact files (`8f012bc35e4f`, `43aa1df07caa`, `af4426646a6e`, head `92180f320305` of 2026-03-16); which one was downloaded can't be told apart. Against the earlier state (up to `545a11bf3255`), only `labeled_train` matches; `labeled_test` differs. So the ClearML `labeled_test` is the version **after** the card's 2026-03-12 fix of mismatched `SD_3.5L-raw` images. Download date: not recorded; between 2026-03-12 11:13 UTC and 2026-09-19 |
| Current upstream (2026-12-09) | Head `92180f32030507ab54a40d6f1b88f39d6cec8178` (2026-03-16 12:24 UTC); public, not gated. `labeled_train` 918 (1 file, 1.229 GB), `labeled_test` 2,419 (1 file, 3.488 GB); also `unlabeled_train`/`unlabeled_test` (~69.8 GB, not used). Features include `image`, `generator`, `uid`, `labels`, prompts and generation parameters |
| Contents (project record) | 918 `labeled_train` + 2,419 `labeled_test`; fields used `image`, `labels`, `uid`, `generator` (`src/datasets/xaigd.py`). The labelled splits contain **AI-generated images only**; the card says the real images are not hosted "due to third-party license restrictions" |
| File hashes (SHA-256) | `labeled_train-00000-of-00001.parquet` `e2237b34c1e0dd80b5012d1db28c5580eaccdb350978248652569f07bcde5710` (1,228,506,864 B); `labeled_test-00000-of-00001.parquet` `f86630ae51ef1103de204c879ad74d70bacaeca258489f2c32102851344a5c75` (3,488,049,189 B). Equal in ClearML, on the Hub at the four commits, and in the files re-downloaded and re-hashed on 2026-12-09 for the Stage 2 evaluation |
| Project transformations | Labels mapped to 7 artifact categories (unknown labels ignored); polygons rasterised to masks, then pooled to 14 × 14; deterministic resize 224 + normalisation. No file-level modification |
| Split construction | `labeled_train` (918) split by `uid` with `GroupShuffleSplit` (128 candidate splits; among those meeting minimum per-category counts, the one whose validation category rates and size best match the targets; `val_fraction` 0.15, seed 42) into **780 train / 138 internal validation**. Every fake inherits the `uid` of the real image whose caption prompted it, so grouping by `uid` keeps prompt siblings together. Rebuilt and checked on 2026-12-09 (`scripts/verify_xaigd_split.py`, [outputs/stage2_clean_evaluation/split_verification.json](../outputs/stage2_clean_evaluation/split_verification.json)): positives 91/43/7/32/67/13/9, UID overlap 0 between train, validation and `labeled_test` |
| Role | **Training** (Stage 2), **model selection and calibration** (138 internal-validation images: epoch 21, artifact thresholds, localisation 0.14), **testing:** `labeled_test` (2,419) was evaluated for an earlier model (`deit_forensics.pt`) and inspected during development, so it is **not an untouched test set**. The deployed `deit_region_calibrated.pt` was evaluated on it for the first time on 2026-12-09 ([outputs/stage2_clean_evaluation/](../outputs/stage2_clean_evaluation/README.md)) |
| Licence evidence | **Card at matched revision:** `license: cc-by-4.0` and "The dataset is released under the CC BY 4.0 license." in the card at `8f012bc35e4f` and at `92180f320305`; no `LICENSE` file. The field is present in **every** upstream revision. The card's requested citation is Xiao et al., "Unveiling Perceptual Artifacts: A Fine-Grained Benchmark for Interpretable AI-Generated Image Detection", arXiv:2601.19430 (2026); attribution is given in [ATTRIBUTION.md](../ATTRIBUTION.md). The separate GitHub code repository `Coxy7/X-AIGD` is Apache-2.0, which covers its code, not the dataset. Real images (SA-1B, MSCOCO, LAION-2B-en-aesthetic, CC3M) have their own terms and **aren't used** by the labelled splits |
| Still missing, and who can supply it | The download command, URL and date: **the owner's own notes or SageMaker history** (not stored in ClearML). The terms of the generators' outputs: **the X-AIGD authors / generator providers** |

### Pretrained ImageNet backbone

| Field | Evidence |
|---|---|
| Source (project record) | `timm.create_model("deit_tiny_patch16_224.fb_in1k", pretrained=True)` (`src/models/stage1_classifiers.py`); `pretrained: True` in `deit_tiny_detector.pt`; timm `1.0.3` |
| Historical revision | **Missing** (Hub file revision used on SageMaker not recorded) |
| Transformations / role | Initialisation; fine-tuned in Stage 1 (lr 3e-5, wd 0.01). Stage 2 starts from the Stage 1 checkpoint (`pretrained=False`), so the ImageNet-derived weights are in both deployed models |
| Licence evidence | **Current upstream only:** the model card at `80e968688553` (current revision) states `license: apache-2.0` and "Trained on ImageNet-1k by paper authors"; no `LICENSE` file. The revision used for training is unknown, so this is not a matched-revision check. ImageNet's own terms are separate and unresolved |

### Project checkpoints (deployed)

| Checkpoint | Trained on | Selected on | Initialised from |
|---|---|---|---|
| `checkpoints/deit_tiny_detector.pt` | Tiny-GenImage `train` minus held-out generators (21,600) | internal validation (2,400); seed 42 | `deit_tiny_patch16_224.fb_in1k` |
| `checkpoints/deit_region_calibrated.pt` | X-AIGD `labeled_train` (780) | internal validation (138); seed 42 | `deit_tiny_detector.pt` |

## Dataset-derived images committed to this repository

**55 image files** under `outputs/` (plus result-view screenshots under `docs/screenshots/`) derive from **16 distinct source images**. Pixel comparison found 8 groups of byte-identical duplicates. The images carry no embedded notice; since 2026-12-09 the X-AIGD attribution, licence statement and list of changes for them are in [ATTRIBUTION.md](../ATTRIBUTION.md). No Tiny-GenImage image is committed.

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

**Source evidence:** `outputs/vlm/step75_category_review/results.json` and `outputs/improvement/step94b/audit_results.json` record a `validation_index` (0–137, matching the 138-image X-AIGD internal-validation split) and, for step 75, an `annotated_category` from the X-AIGD-derived categories. **Not recorded:** each image's X-AIGD `uid` and `generator`. They can be recovered by re-creating the seed-42 UID split from the ClearML version or the hash-matched upstream `labeled_train` (identical bytes); that needs the 1.229 GB download. The identification as X-AIGD images is therefore **strongly indicated, not proven**. Nothing was removed, replaced or added in this step.

## Local copies used for the 2026-12-09 evaluations

The Stage 1 evaluations used the four Tiny-GenImage `validation-*` shards from `6fe130484ab9`, and the Stage 2 evaluation used both X-AIGD labelled files from `8f012bc35e4f`. All were downloaded outside the repository (`~/tracelens-eval/`) and re-hashed against the SHA-256s above before use; none is in Git. Earlier audit content: ~164 KB of Hugging Face dataset-card files and ~12 KB of ClearML `state` manifests (`~/.clearml/cache/`). Because the hashes match, the upstream files at the matched commits are byte-identical to the ClearML files, so either source gives the same data. ClearML can only fetch a whole version: `get_local_copy()` downloads all its chunks.

| Data | Source | Size |
|---|---|---|
| Stage 1 test split (Tiny-GenImage `validation`, 7,000) | ClearML version `fa50f8f5…`, or upstream `89c4fe9efd0e` (hash-matched) | upstream `validation` shards only: **1.736 GB** (4 files). ClearML: the whole version, **8.34 GB** of chunks (8.36 GB unpacked) |
| Stage 2 internal validation (138, from X-AIGD `labeled_train`) | ClearML version `e89e43f6…`, or upstream `92180f320305` (hash-matched) | upstream `labeled_train` only: **1.229 GB**. ClearML: the whole version, **4.71 GB** of chunks (4.72 GB unpacked) |
| Stage 2 `labeled_test` (2,419) | same | upstream **3.488 GB** (post-fix state, as in ClearML) |
| Disk | — | the parquet files plus the `datasets` Arrow cache, roughly 2× the parquet size. This Mac has ~117 GiB free |

## Open provenance questions

1. ~~ClearML records and hash comparison~~: done 2026-12-09 (above). Both versions match an upstream data state file for file.
2. The exact commit within each matching set, the download date and the command: the **owner's own download notes or SageMaker history**. ClearML doesn't store them.
3. Terms of the Kaggle original of Tiny-GenImage and of its "Real" images: **the Kaggle / Hugging Face maintainers**.
4. Terms for generator outputs in both datasets: **the dataset authors and generator providers**.
5. `uid` and `generator` of each committed image: re-create the seed-42 split from the ClearML version.
6. ~~A `labeled_test` evaluation of the deployed region model~~: measured 2026-12-09 ([outputs/stage2_clean_evaluation/](../outputs/stage2_clean_evaluation/README.md)). Whether an earlier one exists in ClearML is no longer needed for the release.
