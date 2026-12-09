# TraceLens — Licensing and attribution review

**Status (2026-12-09): no licence has been applied.** This is a review, not legal advice. The repository has no `LICENSE` file, so by default nobody else may copy, modify or redistribute it. No licence will be added until the owners named below decide, because the work comes from a team university project and ownership has not been confirmed.

## What is in the repository, and who it comes from

| Part | Where | Origin in the repository record | Ownership / permission status | Decision needed |
|---|---|---|---|---|
| TraceLens application code (2026-12) | `server/`, `frontend/src/`, `deploy/`, `scripts/verify_docker.sh`, `tests/e2e/`, `tests/test_server.py`, CI, README | Written for this portfolio version on branch `tracelens/dev` | Repository owner's own work, though parts wrap research code (next row) | Licence for this layer, if any |
| Research code (2026 UTS 32040 Industry Project) | `src/`, research `scripts/`, `docs/research/` | Team project "Evidence-Based AI Image Forensics using Vision-Language Models". Git history shows a single committer account, but the handover material describes team work. **Team members are not named anywhere in the repository** | **Unconfirmed.** Depends on the team's agreement, the UTS subject/IP terms and any industry-partner agreement | Confirm ownership, and get the team's agreement before any open licence |
| Model checkpoints | `checkpoints/*.pt` (deployed: `deit_tiny_detector.pt`, `deit_region_calibrated.pt`) | Produced by the team's training runs. Stage 1 was fine-tuned from timm's ImageNet-pretrained DeiT-Tiny weights (`pretrained=not args.scratch` in `src/training/train_detector.py`); trained on Tiny-GenImage and X-AIGD-Labeled | Same as the research code, **plus** the terms of the pretrained weights and of both training datasets | Whether the weights may be redistributed publicly at all, and under what terms |
| Datasets | **Not in the repository.** Referenced by ClearML dataset IDs (`fa50f8f5…` Tiny-GenImage, `e89e43f6…` X-AIGD-Labeled) | Third-party datasets obtained through the project's ClearML workspace; the exact upstream source is **not recorded** (see [data/README.md](../data/README.md) "Provenance record") | Upstream licences **not recorded** in the repository | Find and record each dataset's source and terms |
| Optional language model | Not in the repository; Qwen2.5-VL-3B-Instruct loaded from a local Hugging Face cache, off in the deployment | Third party | Its model-card licence applies | None while it is off and not redistributed |
| Third-party software | npm and pip dependencies, Caddy (container image) | Third party | Their own licences (pinned in `package-lock.json`, `requirements-docker.lock.txt`) | None, beyond keeping their notices if you redistribute them |

## Licence records: what exists (checked 2026-12-09)

**In the repository:** no `LICENSE`, `NOTICE`, `CITATION`, model card or data card; GitHub reports no licence. `data/README.md` records only the ClearML dataset IDs. `frontend/package-lock.json` records an npm licence for every package (MIT 186, Apache-2.0 15, ISC 12, BSD 8, plus BlueOak-1.0.0, Python-2.0 and CC-BY-4.0 for `caniuse-lite`, which is build-time only). `requirements-docker.lock.txt` records no licences.

**Exact sources are missing.** The project records only ClearML dataset IDs, plus a note that the snapshots came from Hugging Face without naming the repository. Full provenance, the role of each dataset in training, selection and testing, and who can fill the gaps are in [data/README.md](../data/README.md). The upstream statements below are for **similarly named public releases**. They are *upstream claims, not permissions*, and they are **not** assumed to describe this project's data.

Each kind of terms is listed separately. No single licence is taken to cover the others.

### 1. Dataset terms (the images and annotations as distributed)

| Dataset (project version) | Project record | Public candidate and its stated terms | Status |
|---|---|---|---|
| Tiny-GenImage v1.0 (`fa50f8f5…`) | none | `TheKernel01/Tiny-GenImage` (Hugging Face): `cc-by-nc-sa-4.0`; credits Kaggle `yangsangtai/tiny-genimage` (terms not checked) | **Unresolved:** source unknown |
| X-AIGD-Labeled v1.0 (`e89e43f6…`) | none | `Coxy7/X-AIGD` (Hugging Face): `cc-by-4.0` | **Unresolved:** source unknown |

**Dataset images in the public repository:** about 55 image files under `outputs/` are dataset images or derivatives. The ones used by tests, the README example and the UI screenshots appear to be X-AIGD internal-validation images (inferred from `validation_index` and `annotated_category`; see data/README.md). Redistributing them depends on the unresolved dataset terms above.

### 2. Dataset-code terms (loaders and tooling published with a dataset)

| Item | Stated terms | Relevance |
|---|---|---|
| `github.com/Coxy7/X-AIGD` | Apache-2.0 (README and LICENSE) | Covers that repository's **code only**, not the dataset. This project uses its own loaders (`src/datasets/xaigd.py`), so no X-AIGD code is copied here as far as the repository shows |
| Tiny-GenImage tooling | none identified | Project loaders are its own (`src/datasets/tiny_genimage.py`) |

### 3. Pretrained-weight terms

| Weights | Stated terms | Notes |
|---|---|---|
| `timm/deit_tiny_patch16_224.fb_in1k` (initialisation of both deployed checkpoints) | model card tag `apache-2.0`; "Trained on ImageNet-1k by paper authors" | The weight-file revision used on SageMaker isn't recorded. ImageNet's own terms are separate and **unresolved** |
| Project checkpoints (`checkpoints/*.pt`) | **none chosen** | Derived from the weights above plus the training data in §1. Which upstream obligations carry over (attribution; NonCommercial/ShareAlike if Tiny-GenImage is CC BY-NC-SA) is **unresolved** and not decided here |
| Qwen2.5-VL-3B-Instruct (optional, off, not redistributed) | its model card | Not used by the deployment |

### 4. Generated-image terms (images inside the datasets)

| Generators | Terms | Status |
|---|---|---|
| Tiny-GenImage: ADM, BigGAN, GLIDE, Midjourney, SD 1.4, SD 1.5, VQDM, Wukong (generator mapping in `outputs/stage1_evaluation/deit_tiny/final_evaluation.json`) | each model or service has its own output terms (Midjourney is a commercial service) | **Not checked** |
| X-AIGD generators | not recorded in project outputs | **Unknown** |
| "Real" images in both datasets | source not recorded | **Unknown** |

### Who can supply the missing evidence

- **ClearML workspace owner or dataset creator:** upstream repository, revision, download script, any filtering, file manifests.
- **Upstream dataset maintainers / X-AIGD authors:** dataset terms, real-image sources, generator list.
- **UTS 32040 subject coordinator / industry partner / team:** ownership of the code and checkpoints, and permission to publish.

## Attribution that is kept as is

- README "Credits and licence", `docs/research/README.md` and the site footer credit the UTS 32040 Industry Project.
- Technical references (DeiT/timm, Qwen2.5-VL, Tiny-GenImage, X-AIGD, ClearML dataset IDs) and the research handover documents in `docs/research/handover/` are unchanged.
- **Claude attribution:** future Claude attribution is disabled in `~/.claude/settings.json` (`"attribution": {"commit": "", "pr": "", "sessionUrl": false}`). Eight commits that were already pushed carry a `Co-Authored-By: Claude …` trailer. They were **not** rewritten or force-pushed. A squash merge of PR #1 with the prepared message produces one commit without them on `main`; the branch history keeps them.

## Decisions for the repository owner

1. **Who owns the research code and checkpoints?** Check the UTS 32040 subject terms, any industry-partner or IP agreement, and ask the team.
2. **May the trained weights be public?** The repository and the checkpoints are already public on GitHub. If the dataset or partner terms forbid redistribution, the checkpoints may need to be removed from future commits. History cannot be "un-published" without a rewrite, which you have ruled out.
3. **How should team members be credited?** Names (with each person's consent), roles, or the project name only (the current state).
4. **Which licence, if any, for each layer?** Options include keeping "all rights reserved" (the current default), a permissive licence for the TraceLens application layer only (for example MIT or Apache-2.0, once you're sure you own it), and separate terms for the weights. Don't choose a single blanket licence for code, weights and data together.
5. **Dataset provenance and obligations:** get the exact source of each ClearML version (data/README.md "Open provenance questions"), then decide what attribution and licence notices the public checkpoints need. Similarly named public releases are tagged CC BY-NC-SA 4.0 (Tiny-GenImage) and CC BY 4.0 (X-AIGD), but those are not confirmed as this project's sources.
6. **Generated- and real-image terms:** decide whether generator output terms or real-image sources (§4) affect publishing the checkpoints or demo images. Needs the dataset authors' records.

No licence has been changed and no checkpoint removed. Both wait on these decisions.
