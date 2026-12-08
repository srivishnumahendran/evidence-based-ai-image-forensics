# TraceLens — Licensing and attribution review

**Status (2026-12-07): no licence has been applied.** This is a review, not legal advice. The repository has no `LICENSE` file, so by default nobody else may copy, modify or redistribute it. No licence will be added until the owners named below decide, because the work comes from a team university project and ownership has not been confirmed.

## What is in the repository, and who it comes from

| Part | Where | Origin in the repository record | Ownership / permission status | Decision needed |
|---|---|---|---|---|
| TraceLens application code (2026-12) | `server/`, `frontend/src/`, `deploy/`, `scripts/verify_docker.sh`, `tests/e2e/`, `tests/test_server.py`, CI, README | Written for this portfolio version on branch `tracelens/dev` | Repository owner's own work, though parts wrap research code (next row) | Licence for this layer, if any |
| Research code (2026 UTS 32040 Industry Project) | `src/`, research `scripts/`, `docs/research/` | Team project "Evidence-Based AI Image Forensics using Vision-Language Models". Git history shows a single committer account, but the handover material describes team work. **Team members are not named anywhere in the repository** | **Unconfirmed.** Depends on the team's agreement, the UTS subject/IP terms and any industry-partner agreement | Confirm ownership, and get the team's agreement before any open licence |
| Model checkpoints | `checkpoints/*.pt` (deployed: `deit_tiny_detector.pt`, `deit_region_calibrated.pt`) | Produced by the team's training runs. Stage 1 was fine-tuned from timm's ImageNet-pretrained DeiT-Tiny weights (`pretrained=not args.scratch` in `src/training/train_detector.py`); trained on Tiny-GenImage and X-AIGD-Labeled | Same as the research code, **plus** the terms of the pretrained weights and of both training datasets | Whether the weights may be redistributed publicly at all, and under what terms |
| Datasets | **Not in the repository.** Referenced by ClearML dataset IDs (`fa50f8f5…` Tiny-GenImage, `e89e43f6…` X-AIGD-Labeled) | Third-party datasets obtained through the project's ClearML workspace | Upstream licences **not recorded** in the repository | Find and record each dataset's licence/terms of use |
| Optional language model | Not in the repository; Qwen2.5-VL-3B-Instruct loaded from a local Hugging Face cache, off in the deployment | Third party | Its model-card licence applies | None while it is off and not redistributed |
| Third-party software | npm and pip dependencies, Caddy (container image) | Third party | Their own licences (pinned in `package-lock.json`, `requirements-docker.lock.txt`) | None, beyond keeping their notices if you redistribute them |

## Attribution that is kept as is

- README "Credits and licence", `docs/research/README.md` and the site footer credit the UTS 32040 Industry Project.
- Technical references (DeiT/timm, Qwen2.5-VL, Tiny-GenImage, X-AIGD, ClearML dataset IDs) and the research handover documents in `docs/research/handover/` are unchanged.
- **Claude attribution:** future Claude attribution is disabled in `~/.claude/settings.json` (`"attribution": {"commit": "", "pr": "", "sessionUrl": false}`). Eight commits that were already pushed carry a `Co-Authored-By: Claude …` trailer. They were **not** rewritten or force-pushed. A squash merge of PR #1 with the prepared message produces one commit without them on `main`; the branch history keeps them.

## Decisions for the repository owner

1. **Who owns the research code and checkpoints?** Check the UTS 32040 subject terms, any industry-partner or IP agreement, and ask the team.
2. **May the trained weights be public?** The repository and the checkpoints are already public on GitHub. If the dataset or partner terms forbid redistribution, the checkpoints may need to be removed from future commits. History cannot be "un-published" without a rewrite, which you have ruled out.
3. **How should team members be credited?** Names (with each person's consent), roles, or the project name only (the current state).
4. **Which licence, if any, for each layer?** Options include keeping "all rights reserved" (the current default), a permissive licence for the TraceLens application layer only (for example MIT or Apache-2.0, once you're sure you own it), and separate terms for the weights. Don't choose a single blanket licence for code, weights and data together.
