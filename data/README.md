# Data

The final training code uses the two finalized **ClearML Dataset** versions created for this project.

- Tiny-GenImage v1.0: `fa50f8f521e84d869134e01276c31843`
- X-AIGD-Labeled v1.0: `e89e43f6109e4020aac0952af699531b`

The training scripts call `Dataset.get(dataset_id=...)` and use `get_local_copy()` so AWS training uses the exact immutable dataset versions that were inspected before training.

The ClearML datasets contain original parquet shards only. `datasets.load_dataset("parquet", ...)` creates its own local Arrow cache when training starts, so allow sufficient disk space on AWS.

Do not commit downloaded datasets, ClearML cache directories, or credentials to Git.

---

## Provenance record (audited 2026-12-09)

**Method:** repository files, Git history (all branches), checkpoint metadata (`torch.load(..., weights_only=True)`), run summaries under `outputs/`, and the handover docs. **ClearML itself was not queried:** this Mac has no `~/clearml.conf`, and no ClearML export is in the repository.

Legend: **Recorded** = stated in a project file (cited). **Missing** = no project record; who can supply it is named. Similarly named public datasets are **not** assumed to be the originals.

### Tiny-GenImage v1.0 (ClearML `fa50f8f521e84d869134e01276c31843`)

| Field | Evidence |
|---|---|
| Exact upstream source | **Missing.** The only record is "Training therefore does **not** redownload the source datasets from Hugging Face" (`docs/research/handover/TRAINING_SKELETON_README.md`), which implies a Hugging Face origin but names no repository, revision or download script. Git history contains no creation or upload script (no `Dataset.create`/`add_files`, no Hugging Face dataset IDs before 2026-12-09) |
| Upstream version / revision | **Missing** (no Hugging Face commit hash or download date) |
| Project version | Recorded: ClearML ID above, "v1.0"; also stored in `checkpoints/deit_tiny_detector.pt` (`dataset_id`) and `outputs/stage1/deit_tiny_full/summary.json` |
| Contents | Recorded: 28,000 `train` + 7,000 official `validation` records; 14 `train-*.parquet` + 4 `validation-*.parquet` shards expected by `scripts/verify_clearml_datasets.py`. Fields `image`, `label`, `generator`. Generator IDs (`final_evaluation.json`): Real 0, ADM 1, BigGAN 2, GLIDE 3, Midjourney 4, SD14 5, SD15 6, VQDM 7, Wukong 8 |
| Project transformations | Recorded: Midjourney and Wukong fakes removed from Stage 1 training (held out); internal split stratified by label + generator, seed 42: **21,600 train / 2,400 internal validation** (`outputs/stage1/deit_tiny_full/summary.json`). Training transforms: resize 256, RandomResizedCrop 224 (scale 0.90–1.0), horizontal flip, ImageNet normalisation; evaluation: resize 224 + normalisation (`src/datasets/tiny_genimage.py`). No file-level modification of the shards is recorded |
| Role | **Training** (Stage 1 detector), **model selection and threshold** (internal validation: best epoch 2, threshold 0.514108), **testing** (official 7,000 validation split, used only after selection: overall AUROC 0.9458, held-out generators 0.8740; `outputs/stage1_evaluation/deit_tiny/final_evaluation.json`) |
| Licence evidence | **Missing from the project.** Not settled by a similarly named copy: a public Hugging Face copy, `TheKernel01/Tiny-GenImage`, is tagged `cc-by-nc-sa-4.0` and credits a Kaggle original, `yangsangtai/tiny-genimage`. **Neither is shown to be this project's source** |
| Who can supply the missing evidence | The ClearML workspace owner, or the team member who created the dataset version: `Dataset.get(dataset_id=…)` metadata, description, parent datasets, upload task, and the original download script or notebook. The upstream maintainer for its licence |

### X-AIGD-Labeled v1.0 (ClearML `e89e43f6109e4020aac0952af699531b`)

| Field | Evidence |
|---|---|
| Exact upstream source | **Missing.** Same Hugging Face implication as above, no repository named. The code avoids downloading "X-AIGD unlabeled splits" (`TRAINING_SKELETON_README.md`), consistent with a source that has labelled and unlabelled splits, but that doesn't identify it |
| Upstream version / revision | **Missing** |
| Project version | Recorded: ClearML ID above, "v1.0"; also in `checkpoints/deit_region_calibrated.pt` (`dataset_id`) and `outputs/stage2/deit_region_full/summary.json` |
| Contents | Recorded: 918 `labeled_train` + 2,419 `labeled_test` records (`labeled_train-*.parquet`, `labeled_test-*.parquet`). Fields used: `image`, `labels` (category + polygon points), `uid`, `generator` (`src/datasets/xaigd.py`). Generator names are **not** recorded in project outputs |
| Project transformations | Recorded: labels mapped to 7 artifact categories (unknown labels ignored); polygons rasterised to masks, then pooled to a 14 × 14 grid; deterministic resize 224 + normalisation (no augmentation). UID-grouped split, seed 42: **780 train / 138 internal validation** (`split_method uid_group_shuffle_balanced`) |
| Role | **Training** (Stage 2 heads + last 2 blocks), **model selection and calibration** (138 internal-validation images: best epoch 21, artifact thresholds, localisation threshold 0.14; `calibration_split` "X-AIGD UID-grouped internal validation, seed 42"), **testing:** `labeled_test` was evaluated for an earlier Stage 2 model (`checkpoints/deit_forensics.pt`; `outputs/stage2_evaluation_original_bce/`), and results "were inspected during development" (`docs/REPORT_RESULTS.md`). **No `labeled_test` result for the deployed `deit_region_calibrated.pt` is recorded** |
| Licence evidence | **Missing from the project.** Not settled by the public page: `Coxy7/X-AIGD` on Hugging Face is tagged `cc-by-4.0`, and its code repository `github.com/Coxy7/X-AIGD` states Apache-2.0. **Not shown to be this project's source** |
| Who can supply the missing evidence | The ClearML workspace owner or dataset creator (as above). The X-AIGD authors (ICLR 2026, arXiv 2601.19430) for dataset terms and image-generator terms |

### Pretrained ImageNet backbone

| Field | Evidence |
|---|---|
| Exact source | Recorded in code: `timm.create_model("deit_tiny_patch16_224.fb_in1k", pretrained=True)` (`src/models/stage1_classifiers.py`, `DEFAULT_DEIT_MODEL`); `pretrained: True` stored in `deit_tiny_detector.pt`. timm pinned at `1.0.3` (`requirements.txt`) |
| Version | **Partly missing:** timm resolves the weights from the Hugging Face Hub (`timm/deit_tiny_patch16_224.fb_in1k`); the file revision or hash used on SageMaker isn't recorded |
| Transformations | Fine-tuned end to end in Stage 1 (lr 3e-5, wd 0.01). Stage 2 does **not** reload ImageNet weights (`pretrained=False`); it starts from the Stage 1 checkpoint (`stage1_checkpoint` in `deit_region_calibrated.pt`), so the ImageNet-derived weights carry through to both deployed models |
| Role | Initialisation only |
| Licence evidence | The model card (checked 2026-12-09) is tagged `apache-2.0` and says "Trained on ImageNet-1k by paper authors". ImageNet's own terms are separate and not settled here |
| Who can supply the missing evidence | Re-resolving the weights with timm 1.0.3 gives the current Hub revision, but not the one used on SageMaker unless the SageMaker cache (`~/.cache/huggingface`) still exists |

### Project checkpoints (deployed)

| Checkpoint | Trained on | Selected on | Initialised from |
|---|---|---|---|
| `checkpoints/deit_tiny_detector.pt` | Tiny-GenImage `train` minus held-out generators (21,600) | internal validation (2,400); seed 42 | `deit_tiny_patch16_224.fb_in1k` |
| `checkpoints/deit_region_calibrated.pt` | X-AIGD `labeled_train` (780) | internal validation (138); seed 42 | `deit_tiny_detector.pt` |

The other checkpoints in `checkpoints/` are earlier experiments and are not deployed. Their provenance follows the same datasets (see `docs/REPORT_RESULTS.md`).

### Dataset images redistributed in this public repository

The repository contains images derived from the datasets, not only references to them:

| Files | Likely source | Evidence |
|---|---|---|
| `outputs/vlm/step75_category_review/image_{0,1,3,5,10,17,25}_original.png` and their crops/overlays; `outputs/vlm/step78_live_crops/image_{0,17}_original.png` (used by `tests/`, `verify_api.py`, the README `curl` example and the UI screenshots in `docs/screenshots/`) | X-AIGD-Labeled, internal validation split | **Inferred, not recorded:** `results.json` gives `validation_index` 0/3/10/5/1/17/25 with an `annotated_category` from the 7 X-AIGD-derived artifact categories. The UID and generator of each image aren't recorded |
| `outputs/qa/xaigd_ground_truth_overlay.png` and other QA figures | X-AIGD-Labeled | file name |
| Remaining images under `outputs/` (55 image files in total) | dataset images or derivatives | not individually traced |

The licence of these images follows the dataset terms (LICENSING.md §1, §4), which are **unresolved**. They were not removed (no removals before the licensing decisions).

## Open provenance questions

1. Which Hugging Face repositories and revisions were downloaded into each ClearML version, by whom and when? Ask the **ClearML workspace owner or dataset creator**; dataset metadata or the upload task should hold it.
2. Were any files filtered, re-encoded or relabelled before upload? Ask the **dataset creator**; the parquet manifests in ClearML can be compared with upstream.
3. Licence and terms of each original dataset, including the Kaggle original of Tiny-GenImage if that is the source. Ask the **upstream maintainers**.
4. Terms of the images produced by each generator (ADM, BigGAN, GLIDE, Midjourney, SD 1.4/1.5, VQDM, Wukong in Tiny-GenImage; X-AIGD's generators aren't recorded). Ask the **dataset authors and generator providers**.
5. The source and terms of the "Real" images in both datasets. **Not recorded**; ask the dataset authors.
6. The X-AIGD `uid` and generator for each redistributed image above. Recoverable from the 138-image validation split with ClearML access (same seed-42 split).
7. Whether a `labeled_test` evaluation of the deployed region model exists on SageMaker or in ClearML. Ask the **team / ClearML workspace owner**.

To close questions 1–2 with ClearML access, run `python scripts/verify_clearml_datasets.py`, and read `clearml.Dataset.get(dataset_id=…)` metadata (`.name`, `.project`, `.tags`, `.get_metadata()`, `.list_files()`, parents). Record the output here.
