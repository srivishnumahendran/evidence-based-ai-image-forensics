# Attribution and third-party notices

This file credits the work and data that TraceLens builds on. **It is not a licence:** no licence has been chosen for this repository's own code, documentation or checkpoints ([docs/LICENSING.md](docs/LICENSING.md)). Nothing here claims that a use has been legally cleared.

## The project

- TraceLens and the research it is built on were done by the repository owner (GitHub `srivishnumahendran`), working alone.
- The research was a UTS 32040 Industry Project (2026), "Evidence-Based AI Image Forensics using Vision-Language Models". This credit records where the work was done. It doesn't imply review or endorsement by UTS or anyone else.
- Some commits pushed before 2026-12-09 carry a `Co-Authored-By: Claude` trailer from an AI coding assistant. They were left unchanged.

## X-AIGD dataset: images in this repository

**Source:** X-AIGD, by Yao Xiao, Weiyan Chen, Jiahao Chen, Zijie Cao, Weijian Deng, Binbin Yang, Ziyi Dong, Xiangyang Ji, Wei Ke, Pengxu Wei and Liang Lin.
- **Dataset:** <https://huggingface.co/datasets/Coxy7/X-AIGD>, labelled split `labeled_train`, data state of commit `8f012bc35e4f`.
- **Paper:** "Unveiling Perceptual Artifacts: A Fine-Grained Benchmark for Interpretable AI-Generated Image Detection", arXiv:2601.19430 (2026).

**Licence stated by the dataset card:** "The dataset is released under the CC BY 4.0 license." The card's metadata reads `license: cc-by-4.0`, checked at commits `8f012bc35e4f` and `92180f320305` on 2026-12-09. Licence text: <https://creativecommons.org/licenses/by/4.0/>.

**Material here:** 55 image files under `outputs/` and 6 result screenshots under `docs/screenshots/` show or derive from 16 images of the X-AIGD labelled training data. The identification is strongly indicated by recorded split indices, but not proven image by image. The list is in [data/README.md](data/README.md#dataset-derived-images-committed-to-this-repository).

**Changes made:**
- resized;
- cropped;
- overlaid with model score maps and region outlines;
- combined into collages;
- shown inside screenshots of the TraceLens interface.

The overlays are outputs of this project's models. They are not X-AIGD annotations, except in `outputs/qa/xaigd_ground_truth_overlay.png`, which, as its name says, draws X-AIGD's ground-truth annotations.

**No endorsement:** the X-AIGD authors haven't reviewed or endorsed TraceLens.

**Open question:** each image was produced by a third-party generator. Whether those generators' output terms add conditions is an open question in [docs/LICENSING.md](docs/LICENSING.md).

Citation requested by the dataset card:

```bibtex
@article{xiao2026unveiling,
  title={Unveiling Perceptual Artifacts: A Fine-Grained Benchmark for Interpretable AI-Generated Image Detection},
  author={Xiao, Yao and Chen, Weiyan and Chen, Jiahao and Cao, Zijie and Deng, Weijian and Yang, Binbin and Dong, Ziyi and Ji, Xiangyang and Ke, Wei and Wei, Pengxu and Lin, Liang},
  journal={arXiv preprint arXiv:2601.19430},
  year={2026}
}
```

The Stage 2 model, `checkpoints/deit_region_calibrated.pt`, was trained, calibrated and evaluated on X-AIGD's labelled splits. X-AIGD's real images weren't used.

## Tiny-GenImage dataset: used to train the Stage 1 model

**Source:** Tiny-GenImage, <https://huggingface.co/datasets/TheKernel01/Tiny-GenImage>, data state of commit `6fe130484ab9` (identical files at `89c4fe9efd0e`).
- The card names its original as <https://www.kaggle.com/datasets/yangsangtai/tiny-genimage>.

**Licence stated by the dataset card:** `license: cc-by-nc-sa-4.0`, checked at both commits on 2026-12-09. Licence text: <https://creativecommons.org/licenses/by-nc-sa/4.0/>.

**Use here:**
- The Stage 1 model, `checkpoints/deit_tiny_detector.pt`, was trained and evaluated on it.
- No Tiny-GenImage image is committed to this repository.
- Whether its terms apply to the trained weights is an open question in [docs/LICENSING.md](docs/LICENSING.md). This notice doesn't settle it.

## Pretrained weights

**Both checkpoints start from** timm `deit_tiny_patch16_224.fb_in1k`: DeiT, by Touvron et al., "Training data-efficient image transformers & distillation through attention", ICML 2021.
- Weights from <https://github.com/facebookresearch/deit>, distributed by timm, <https://huggingface.co/timm/deit_tiny_patch16_224.fb_in1k>.
- That model card states `apache-2.0`, checked at its current revision `80e968688553` on 2026-12-09. The revision used for training isn't recorded.
- The card says the weights were trained on ImageNet-1k, whose terms are separate.

## Software

**Runtime dependencies:** PyTorch, timm, FastAPI, React, Vite, lucide and Caddy, plus the other packages in `requirements*.txt` and `frontend/package-lock.json`. Each is used under its own licence. `frontend/package-lock.json` records each npm package's licence.

**Optional VLM:** Qwen2.5-VL-3B-Instruct, which is off in the deployment and not redistributed, is under its own model licence.
