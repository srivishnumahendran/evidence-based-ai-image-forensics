# TraceLens — Licensing and attribution review

**Status (2026-12-09): no licence has been applied.** This is a review, not legal advice. The repository has no `LICENSE` file, so by default nobody else may copy, modify or redistribute it. No licence will be added until ownership is confirmed. The work was done for a university subject (UTS 32040 Industry Project), and the subject's IP terms and any partner agreement haven't been checked.

## What is in the repository, and who it comes from

| Part | Where | Origin in the repository record | Ownership / permission status | Decision needed |
|---|---|---|---|---|
| TraceLens application code (2026-12) | `server/`, `frontend/src/`, `deploy/`, `scripts/verify_docker.sh`, `tests/e2e/`, `tests/test_server.py`, CI, README | Written for this portfolio version on branch `tracelens/dev` | Repository owner's own work, though parts wrap research code (next row) | Licence for this layer, if any |
| Research code (2026 UTS 32040 Industry Project) | `src/`, research `scripts/`, `docs/research/` | Project "Evidence-Based AI Image Forensics using Vision-Language Models". **The owner states they did this project work alone** (2026-12-09), consistent with Git history (one author). An earlier version of this review said other people contributed; that had no evidence behind it and is withdrawn | **Unconfirmed legal ownership.** Doing the work alone doesn't by itself settle ownership: the UTS subject/IP terms and any industry-partner agreement still need checking | Confirm ownership under those terms before any licence |
| Model checkpoints | `checkpoints/*.pt` (deployed: `deit_tiny_detector.pt`, `deit_region_calibrated.pt`) | Trained by the owner. Stage 1 was fine-tuned from timm's ImageNet-pretrained DeiT-Tiny (`deit_tiny_patch16_224.fb_in1k`), then trained on Tiny-GenImage; Stage 2 starts from Stage 1 and was trained on X-AIGD-Labeled (data/README.md) | Same as the research code, **plus** the terms of the pretrained weights and both training datasets | Whether the weights may be redistributed publicly, and under what terms |
| Datasets | **Not in the repository.** Referenced by ClearML dataset IDs (`fa50f8f5…` Tiny-GenImage, `e89e43f6…` X-AIGD-Labeled) | Third-party datasets. **Owner statement (2026-12-09):** downloaded from `huggingface.co/datasets/TheKernel01/Tiny-GenImage` and `huggingface.co/datasets/Coxy7/X-AIGD` and uploaded to the owner's ClearML project. **ClearML file hashes match** upstream Tiny-GenImage from `6fe130484ab9` (2026-04-03) and X-AIGD from `8f012bc35e4f` (2026-03-12) (see [data/README.md](../data/README.md)) | Upstream licence statements are now recorded in data/README.md; **no legal clearance** | Find and record each dataset's source and terms |
| Optional language model | Not in the repository; Qwen2.5-VL-3B-Instruct loaded from a local Hugging Face cache, off in the deployment | Third party | Its model-card licence applies | None while it is off and not redistributed |
| Third-party software | npm and pip dependencies, Caddy (container image) | Third party | Their own licences (pinned in `package-lock.json`, `requirements-docker.lock.txt`) | None, beyond keeping their notices if you redistribute them |

## Licence records: what exists (checked 2026-12-09)

**In the repository:** no `LICENSE`, `NOTICE`, `CITATION`, model card or data card; GitHub reports no licence. `data/README.md` records the ClearML dataset IDs and, since 2026-12-09, the provenance evidence. `frontend/package-lock.json` records an npm licence for every package (MIT 186, Apache-2.0 15, ISC 12, BSD 8, plus BlueOak-1.0.0, Python-2.0 and CC-BY-4.0 for `caniuse-lite`, which is build-time only). `requirements-docker.lock.txt` records no licences.

**Sources (owner statement, 2026-12-09):** Tiny-GenImage from `huggingface.co/datasets/TheKernel01/Tiny-GenImage`; X-AIGD from `huggingface.co/datasets/Coxy7/X-AIGD`; both uploaded to the ClearML project "Evidence-Based AI Image Forensics". **Historical data state verified by hash (2026-12-09):** the SHA-256 of every ClearML file equals the Hub's LFS SHA-256 at Tiny-GenImage commits `6fe130484ab9`/`89c4fe9efd0e` and X-AIGD commits `8f012bc35e4f` … `92180f320305` (data/README.md). The exact commit within each set, and the download date, aren't recorded. Licence evidence below is from the upstream repositories' **current state and revision history** (Hub API, 2026-12-09). These are *upstream statements, not permissions*, and **not a legal clearance**.

Each kind of terms is listed separately. No single licence is taken to cover the others.

### 1. Dataset terms (images and annotations as distributed)

| Dataset | Upstream statement now | Statement at the hash-matched revisions | Open points |
|---|---|---|---|
| Tiny-GenImage (`TheKernel01/Tiny-GenImage`) | card `license: cc-by-nc-sa-4.0` (head `89c4fe9efd0e`) | `cc-by-nc-sa-4.0` at both matching commits (`6fe130484ab9`, `89c4fe9efd0e`). The field was added 2026-04-02 16:20 UTC (`694d6328fef1`) and was absent at the first data upload (2026-04-01), which the ClearML files do **not** match | The card credits Kaggle `yangsangtai/tiny-genimage`, whose own terms are **unchecked**. Whether the NonCommercial/ShareAlike terms extend to trained weights is **not decided here** |
| X-AIGD (`Coxy7/X-AIGD`) | card `license: cc-by-4.0`; "The dataset is released under the CC BY 4.0 license." (head `92180f320305`) | `cc-by-4.0` at all four matching commits (and in every revision) | CC BY requires attribution (cite the ICLR 2026 paper, arXiv 2601.19430). Real images (SA-1B, MSCOCO, LAION, CC3M) aren't hosted there and aren't used by the labelled splits |

**Dataset images in this public repository:** 55 files under `outputs/` (16 distinct source images) plus 6 result-view screenshots appear to be X-AIGD internal-validation images and derivatives (inventory in data/README.md). They carry no attribution notice yet. If CC BY 4.0 applies, attribution is required. Nothing has been removed or added.

### 2. Dataset-code terms (code published alongside a dataset)

| Item | Stated terms | Relevance |
|---|---|---|
| `github.com/Coxy7/X-AIGD` | Apache-2.0 (README and LICENSE) | Covers that repository's **code only**, not the dataset. The project uses its own loaders (`src/datasets/xaigd.py`); no X-AIGD code is copied here as far as the repository shows |
| `download_real_images.py` in `Coxy7/X-AIGD` (Hugging Face) | dataset repository's terms | Not used by this project |
| Tiny-GenImage tooling | none identified | Project loaders are its own (`src/datasets/tiny_genimage.py`) |

### 3. Pretrained-weight terms

| Weights | Stated terms | Notes |
|---|---|---|
| `timm/deit_tiny_patch16_224.fb_in1k` (initialisation of both deployed checkpoints) | model card tag `apache-2.0`; "Trained on ImageNet-1k by paper authors" | The revision used isn't recorded. ImageNet's own terms are separate and **unresolved** |
| Project checkpoints (`checkpoints/*.pt`) | **none chosen** | Derived from the weights above plus the datasets in §1. Which upstream obligations carry over is **unresolved** |
| Qwen2.5-VL-3B-Instruct (optional, off, not redistributed) | its model card | Not used by the deployment |

### 4. Generated-image terms (images inside the datasets)

| Generators | Terms | Status |
|---|---|---|
| Tiny-GenImage: ADM, BigGAN, GLIDE, Midjourney, SD 1.4, SD 1.5, VQDM, Wukong (generator mapping in `outputs/stage1_evaluation/deit_tiny/final_evaluation.json` and the current card) | each model or service has its own output terms (Midjourney is a commercial service) | **Not checked** |
| X-AIGD: the generator names are in the dataset's `generator` field (e.g. `SD_3.5L-raw` per the card); not recorded in project outputs | each generator's output terms | **Not checked** |
| "Real" images: Tiny-GenImage (source not stated on the card); X-AIGD (not used) | — | **Unknown** for Tiny-GenImage |

### Who can supply the missing evidence

- **The owner's ClearML workspace:** queried 2026-12-09 (metadata only); it doesn't store the download URL, command or date. Only **the owner's notes or SageMaker history** can supply those.
- **Upstream maintainers** (Kaggle/Hugging Face Tiny-GenImage; X-AIGD authors): original-dataset terms, real-image sources, generator terms.
- **UTS 32040 subject coordinator and any industry partner:** IP terms that decide ownership of the code and checkpoints.

## Attribution that is kept as is

- README "Credits and licence", `docs/research/README.md` and the site footer credit the UTS 32040 Industry Project.
- Technical references (DeiT/timm, Qwen2.5-VL, Tiny-GenImage, X-AIGD, ClearML dataset IDs) and the research handover documents in `docs/research/handover/` are unchanged.
- **Claude attribution:** future Claude attribution is disabled in `~/.claude/settings.json` (`"attribution": {"commit": "", "pr": "", "sessionUrl": false}`). Eight commits that were already pushed carry a `Co-Authored-By: Claude …` trailer. They were **not** rewritten or force-pushed. A squash merge of PR #1 with the prepared message produces one commit without them on `main`; the branch history keeps them.

## Decisions for the repository owner

1. **Who owns the research code and checkpoints?** Check the UTS 32040 subject terms and any industry-partner or IP agreement. The owner states they did the work alone; that is recorded, but legal ownership still depends on those terms.
2. **May the trained weights be public?** The repository and the checkpoints are already public on GitHub. If the dataset or partner terms forbid redistribution, the checkpoints may need to be removed from future commits. History cannot be "un-published" without a rewrite, which you have ruled out.
3. **Credit:** the owner did the work alone, so no team credit is needed. Decide how to credit the subject (UTS 32040) and any partner, if their terms require it.
4. **Which licence, if any, for each layer?** Options include keeping "all rights reserved" (the current default), a permissive licence for the TraceLens application layer only (for example MIT or Apache-2.0, once you're sure you own it), and separate terms for the weights. Don't choose a single blanket licence for code, weights and data together.
5. **Dataset obligations:** you've identified the sources as `TheKernel01/Tiny-GenImage` (currently CC BY-NC-SA 4.0) and `Coxy7/X-AIGD` (CC BY 4.0). The ClearML hashes match the upstream data states whose cards say exactly that. Decide what attribution and licence notices the public checkpoints and the 55 committed dataset-derived images need, and whether the NonCommercial terms affect publishing them.
6. **Generated- and real-image terms:** decide whether generator output terms or real-image sources (§4) affect publishing the checkpoints or demo images. Needs the dataset authors' records.

No licence has been changed and no checkpoint removed. Both wait on these decisions.
