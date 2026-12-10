# TraceLens — Licensing and attribution record

**Status (2026-12-09): no licence has been applied.** This is a factual record, not legal advice, and it doesn't claim any use is legally cleared. The repository has no `LICENSE` file, so by default nobody else may copy, modify or redistribute its own content. Checkpoints and images already in the repository stay as they are; nothing was removed and no history was rewritten.

The record has four parts:
- A. Confirmed facts
- B. Notices supported by that evidence
- C. Open questions
- D. Optional licence choices for the owner's code

No single licence is assumed to cover code, weights and data together:
- a dataset's code licence isn't taken to cover its images;
- a dataset's terms aren't taken to decide the terms of weights trained on it.

## A. Confirmed facts

### Authorship

- The repository owner (GitHub `srivishnumahendran`) states that they did all of this project's work alone (2026-12-09). That covers:
  - the research code;
  - the training and checkpoints;
  - the TraceLens application;
  - the documentation.
- Git history shows a single human author, consistent with that statement.
- An earlier version of this record mentioned other contributors without evidence; that was withdrawn.
- **This statement doesn't settle legal ownership** (see C).

### Context

- The research was a UTS 32040 Industry Project (2026), "Evidence-Based AI Image Forensics using Vision-Language Models".
- The subject's IP terms and any partner agreement haven't been reviewed. No endorsement by UTS or anyone else is claimed.

### Upstream terms

Each item below was read from the upstream card or file at the recorded revision on 2026-12-09, through the Hugging Face Hub API (anonymous access). The data-state match is by file hash (see [data/README.md](../data/README.md)).

| Upstream | Revisions whose data files match the project's copy | `LICENSE`/`NOTICE` file in the repository | Card statement at those revisions | Other card facts |
|---|---|---|---|---|
| Tiny-GenImage, `huggingface.co/datasets/TheKernel01/Tiny-GenImage` | `6fe130484ab9…`, `89c4fe9efd0e…` (byte-identical data; which one was downloaded is unknown) | None | `license: cc-by-nc-sa-4.0` at both (the cards differ only by `language: en`) | "Original dataset: yangsangtai/tiny-genimage (Kaggle)". The source of the "Real" images isn't stated |
| X-AIGD, `huggingface.co/datasets/Coxy7/X-AIGD` | `8f012bc35e4f…`, `43aa1df07caa…`, `af4426646a6e…`, `92180f320305…` (byte-identical labelled files) | None | `license: cc-by-4.0` and "The dataset is released under the CC BY 4.0 license." (checked at `8f012bc35e4f` and `92180f320305`; the field is in every revision) | The card requests citation of arXiv:2601.19430 (Xiao et al., 2026). From `92180f320305`, it says the real images aren't hosted "due to third-party license restrictions" and come from SA-1B, MSCOCO, LAION-2B-en-aesthetic and CC3M. The project used only the labelled AI-generated images |
| X-AIGD code, `github.com/Coxy7/X-AIGD` | — | Apache-2.0 (README and LICENSE) | — | Covers that repository's code only. No X-AIGD code is copied here; the project's loaders are its own (`src/datasets/xaigd.py`) |
| DeiT-Tiny weights, `huggingface.co/timm/deit_tiny_patch16_224.fb_in1k` | Current revision `80e968688553…`; **the revision used in training isn't recorded** | None | `license: apache-2.0` | "Trained on ImageNet-1k by paper authors" |

### What is in the repository

| Part | Where | Origin |
|---|---|---|
| Application code | `server/`, `frontend/src/`, `deploy/`, tests, CI | The owner's own work. Parts wrap the research code |
| Research code | `src/`, research `scripts/`, `docs/research/` | The owner's own work for UTS 32040 |
| Deployed checkpoints | `checkpoints/deit_tiny_detector.pt`, `checkpoints/deit_region_calibrated.pt` (other research checkpoints are also tracked) | Trained by the owner from the DeiT-Tiny weights, on Tiny-GenImage (Stage 1) and X-AIGD (Stage 2). See [MODEL_CARD_STAGE1.md](MODEL_CARD_STAGE1.md) and [MODEL_CARD_STAGE2.md](MODEL_CARD_STAGE2.md) |
| Dataset-derived images | 55 files under `outputs/` and 6 screenshots in `docs/screenshots/` | Derived from 16 X-AIGD `labeled_train` images. This is strongly indicated by recorded split indices, not proven per image (inventory in [data/README.md](../data/README.md)). **No Tiny-GenImage image is committed** |
| Datasets | Not in the repository | ClearML versions `fa50f8f5…` and `e89e43f6…`. They are hash-identical to the upstream states above |
| Third-party software | npm and pip dependencies, Caddy | Their own licences. `frontend/package-lock.json` records each npm licence; `requirements-docker.lock.txt` records none |
| Optional VLM | Qwen2.5-VL-3B-Instruct; not in the repository, off in the deployment | Its own model licence |

## B. Notices supported by the evidence

These notices were added on 2026-12-09 in [ATTRIBUTION.md](../ATTRIBUTION.md), and are linked from the README.

**X-AIGD (CC BY 4.0, as the card states):**
- the creators;
- the dataset and licence links;
- the requested citation;
- a list of the changes made to the committed images (resizing, cropping, overlays, collages, screenshots);
- a no-endorsement statement.

This is the attribution that CC BY 4.0 asks for. It doesn't by itself answer the generator-output question in C.

**Tiny-GenImage (CC BY-NC-SA 4.0, as the card states):** the dataset, its named Kaggle original and its card licence, credited as the Stage 1 training data. No Tiny-GenImage image is committed, so no image notice is needed. Whether its terms apply to the weights is open (C).

**DeiT/timm:** credit for the paper and the weights, with the Apache-2.0 card statement.

**Project credit:**
- the owner's sole authorship;
- the UTS 32040 context, without any implied endorsement;
- the pre-existing `Co-Authored-By: Claude` trailers on 8 pushed commits, which are left unchanged. Future Claude attribution is disabled in `~/.claude/settings.json`.

## C. Open publication and reuse questions

| Affected files | Missing fact or decision | Why it matters | Recommended next action |
|---|---|---|---|
| Whole repository, especially `src/`, `checkpoints/` | UTS 32040 subject IP terms and any industry-partner agreement | Doing the work alone doesn't by itself establish who owns it or whether it may be published and licensed | Read the subject outline and IP policy, and any partner agreement; ask the subject coordinator if they're unclear. Record the answer here |
| `checkpoints/deit_tiny_detector.pt` (and other Tiny-GenImage-trained checkpoints) | Whether CC BY-NC-SA 4.0 (NonCommercial, ShareAlike) applies to weights trained on the data, and what the Kaggle original's terms are | It decides whether public redistribution and any commercial use of the weights carries NC/SA conditions | Read the Kaggle `yangsangtai/tiny-genimage` licence; ask the maintainers if needed; get advice if commercial use is planned. Until then, don't describe the weights as freely reusable |
| Tiny-GenImage-trained checkpoints | Source and terms of the dataset's "Real" images (not stated on the card) | Real-image terms may restrict use of models trained on them | Ask the Tiny-GenImage or Kaggle maintainers |
| `checkpoints/deit_region_calibrated.pt` | Whether CC BY 4.0 attribution must travel with the weights, and in what form | It decides what notice a redistributed checkpoint needs | Get advice. Meanwhile ATTRIBUTION.md credits X-AIGD for the Stage 2 model |
| The 55 images under `outputs/` and 6 `docs/screenshots/` | Output terms of the generators that made those images (their `generator` field isn't recorded) | Some generators' terms may add conditions beyond the dataset's CC BY | Optionally recover each image's `uid`/`generator` by rebuilding the seed-42 split (needs the 1.229 GB `labeled_train`); then check those terms or ask the X-AIGD authors |
| Both deployed checkpoints | ImageNet-1k terms behind the pretrained DeiT weights, and the timm revision used | Pretrained-weight obligations may carry into the fine-tuned weights | Read the ImageNet and DeiT terms; record the timm revision if any training log has it |
| `checkpoints/*.pt` (already public on GitHub) | Owner's decision on whether to keep redistributing the weights, and under what terms | The repository is already public; history won't be rewritten, so the decision only affects future commits and releases | Decide after the rows above. Any removal applies only going forward |

## D. Optional licence choices for the owner's own code (no choice made)

These options become available only after ownership is confirmed (first row of C):

- **Keep the default, "all rights reserved".** This is the current state. Others can view the code but may not reuse it.
- **A permissive licence for the code only.** For example MIT or Apache-2.0 for `server/`, `frontend/src/`, `src/` and the scripts. Apache-2.0 adds a patent grant and a NOTICE convention.
- **Separate terms for the checkpoints and documentation.** These would follow the outcome of the dataset rows in C. One licence across code, weights and data isn't recommended.

## Who can supply the missing facts

- **The owner:** the UTS subject terms and any partner agreement; the download notes or SageMaker history (exact upstream commit and download date, which ClearML doesn't store).
- **The Tiny-GenImage / Kaggle maintainers:** the original dataset's terms and the real-image sources.
- **The X-AIGD authors and the generator providers:** generator output terms.
