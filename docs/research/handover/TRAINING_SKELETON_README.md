# Evidence-Based AI Image Forensics using Vision-Language Models

Final training skeleton for the UTS 32040 Industry Project.

## Approved experimental design

### Stage 1 — authenticity detection
Compare four ImageNet-pretrained models under the same split and training protocol:

- ResNet18
- EfficientNet-B0
- MobileNetV3-Large
- DeiT-Tiny

Tiny-GenImage fake images from **Midjourney** and **Wukong** are excluded from Stage-1 training and retained for unseen-generator evaluation. The official Tiny-GenImage validation split is not used for model selection; it is used only after a checkpoint and decision threshold have been selected on an internal validation split.

### Stage 2 — evidence model
The Stage-1 DeiT-Tiny checkpoint is extended with:

- frozen authenticity head: 2 logits
- multi-label artifact head: 7 logits
- patch evidence head: `7 x 14 x 14`

The authenticity head is preserved during X-AIGD training. Only the evidence heads and selected final transformer blocks are trained. Artifact thresholds and the localization threshold are tuned only on an internal split of `labeled_train`; `labeled_test` remains held out for final Stage-2 evaluation.

## Final ClearML datasets

The project is wired to the exact dataset versions already prepared and finalized:

```text
Tiny-GenImage v1.0
Dataset ID: fa50f8f521e84d869134e01276c31843
28,000 train + 7,000 official validation

X-AIGD-Labeled v1.0
Dataset ID: e89e43f6109e4020aac0952af699531b
918 labeled_train + 2,419 labeled_test
```

Training therefore does **not** redownload the source datasets from Hugging Face. ClearML provides the immutable parquet snapshots and the code loads those local parquet shards.

## Key changes in this final version

- ClearML Dataset IDs are the default data source.
- No accidental download of X-AIGD unlabeled splits.
- Stage-1 maximum training increased to **15 epochs** with early stopping patience **4**.
- Warm-up + cosine learning-rate schedule.
- AMP mixed precision and gradient clipping.
- Internal train/validation split is stratified by label + generator.
- Stage-1 checkpoint selection uses **internal validation AUROC**.
- Binary decision threshold is tuned on internal validation for F1 and stored in the checkpoint.
- Final official validation evaluation uses the stored threshold without retuning.
- Expanded Stage-1 metrics: Accuracy, Balanced Accuracy, Precision, Recall/Sensitivity, Specificity, NPV, F1, AUROC, Average Precision/AUPRC, MCC, FPR, FNR, Brier score and log loss.
- Overall, seen-generator, unseen-generator and per-generator evaluation.
- CSV/JSON result exports and ClearML artifacts.
- Inference latency, parameter count and peak GPU memory tracking.
- Stage-2 uses a multi-label stratified internal validation split.
- Stage-2 automatically calculates artifact `pos_weight` from the training split to address the observed X-AIGD imbalance.
- Stage-2 maximum training increased to **30 epochs** with early stopping patience **5**.
- Per-artifact decision thresholds and localization threshold are tuned on internal validation and saved with the checkpoint.

# 1. AWS setup

Python 3.10–3.12 is suitable. On the AWS SageMaker JupyterLab GPU space:

```bash
cd ai_image_forensics_improved
pip install -r requirements.txt
```

Configure ClearML once if the new AWS space does not already have credentials:

```bash
clearml-init
```

Do not commit or share ClearML credentials.

## Verify software

```bash
python scripts/verify_setup.py
```

## Verify the exact ClearML datasets

```bash
python scripts/verify_clearml_datasets.py
```

Then inspect schemas/distributions:

```bash
python scripts/inspect_datasets.py
```

Do not start full GPU training unless those checks pass.

# 2. Stage-1 smoke tests

Run each model for one epoch on a small stratified subset. These are pipeline tests, not report results.

### ResNet18

```bash
python -m src.training.train_detector \
  --model resnet18 \
  --epochs 1 \
  --batch-size 32 \
  --max-train-samples 1000 \
  --max-val-samples 300 \
  --output checkpoints/smoke_resnet18.pt \
  --run-name smoke_resnet18 \
  --clearml \
  --clearml-task-name "Smoke ResNet18"
```

### EfficientNet-B0

```bash
python -m src.training.train_detector \
  --model efficientnet_b0 \
  --epochs 1 \
  --batch-size 32 \
  --max-train-samples 1000 \
  --max-val-samples 300 \
  --output checkpoints/smoke_efficientnet_b0.pt \
  --run-name smoke_efficientnet_b0 \
  --clearml \
  --clearml-task-name "Smoke EfficientNet-B0"
```

### MobileNetV3-Large

```bash
python -m src.training.train_detector \
  --model mobilenet_v3_large \
  --epochs 1 \
  --batch-size 32 \
  --max-train-samples 1000 \
  --max-val-samples 300 \
  --output checkpoints/smoke_mobilenet_v3_large.pt \
  --run-name smoke_mobilenet_v3_large \
  --clearml \
  --clearml-task-name "Smoke MobileNetV3-Large"
```

### DeiT-Tiny

```bash
python -m src.training.train_detector \
  --model deit_tiny \
  --epochs 1 \
  --batch-size 32 \
  --max-train-samples 1000 \
  --max-val-samples 300 \
  --output checkpoints/smoke_deit_tiny.pt \
  --run-name smoke_deit_tiny \
  --clearml \
  --clearml-task-name "Smoke DeiT-Tiny"
```

# 3. Stage-1 baseline runs

The first full controlled comparison uses the same primary hyperparameters for all four models:

```text
max epochs      15
early stopping  4
batch size      32
optimizer       AdamW
learning rate   3e-5
weight decay    0.01
warm-up         10%
scheduler       cosine decay
AMP             enabled on CUDA
grad clip       1.0
input            224 x 224
```

### ResNet18

```bash
python -m src.training.train_detector \
  --model resnet18 \
  --lr 3e-5 \
  --output checkpoints/resnet18_detector.pt \
  --run-name resnet18_baseline \
  --clearml \
  --clearml-task-name "Stage1 ResNet18 baseline"
```

### EfficientNet-B0

```bash
python -m src.training.train_detector \
  --model efficientnet_b0 \
  --lr 3e-5 \
  --output checkpoints/efficientnet_b0_detector.pt \
  --run-name efficientnet_b0_baseline \
  --clearml \
  --clearml-task-name "Stage1 EfficientNet-B0 baseline"
```

### MobileNetV3-Large

```bash
python -m src.training.train_detector \
  --model mobilenet_v3_large \
  --lr 3e-5 \
  --output checkpoints/mobilenet_v3_large_detector.pt \
  --run-name mobilenet_v3_large_baseline \
  --clearml \
  --clearml-task-name "Stage1 MobileNetV3-Large baseline"
```

### DeiT-Tiny

```bash
python -m src.training.train_detector \
  --model deit_tiny \
  --lr 3e-5 \
  --output checkpoints/deit_tiny_detector.pt \
  --run-name deit_tiny_baseline \
  --clearml \
  --clearml-task-name "Stage1 DeiT-Tiny baseline"
```

After these four baseline runs, inspect the ClearML curves before running extra learning-rate trials. The code supports `1e-5`, `3e-5`, `1e-4` (or another justified value), but tuning should be driven by the baseline curves instead of blindly spending GPU time.

# 4. Final Stage-1 evaluation

The checkpoint contains the threshold tuned on the internal validation split. The evaluator uses that saved threshold by default and does **not** tune on the official validation set.

Example:

```bash
python -m src.evaluation.evaluate_detector \
  --model resnet18 \
  --checkpoint checkpoints/resnet18_detector.pt \
  --clearml \
  --clearml-task-name "Final Eval ResNet18"
```

Repeat for each model. Output is written under:

```text
outputs/stage1_evaluation/<model>/
  final_evaluation.json
  per_generator_metrics.csv
```

Generate the comparison table after all four evaluations:

```bash
python scripts/aggregate_stage1_results.py
```

# 5. Stage 2 — DeiT evidence model

Start from the selected Stage-1 DeiT checkpoint:

```bash
python -m src.training.train_evidence \
  --detector-checkpoint checkpoints/deit_tiny_detector.pt \
  --epochs 30 \
  --batch-size 16 \
  --lr 3e-5 \
  --last-n-blocks 2 \
  --output checkpoints/deit_forensics.pt \
  --run-name deit_evidence_baseline \
  --clearml \
  --clearml-task-name "Stage2 DeiT Evidence"
```

The Stage-2 training code:

- uses the finalized X-AIGD ClearML dataset;
- makes a multi-label stratified internal train/validation split;
- computes artifact-class positive weights from the training fold;
- keeps the authenticity head frozen;
- fine-tunes only the final transformer blocks plus evidence heads;
- logs artifact and localization metrics each epoch;
- tunes seven artifact thresholds + one localization threshold only on internal validation;
- writes those thresholds into the best checkpoint.

Final X-AIGD `labeled_test` evaluation:

```bash
python -m src.evaluation.evaluate_evidence \
  --checkpoint checkpoints/deit_forensics.pt \
  --clearml \
  --clearml-task-name "Final Stage2 Evidence Evaluation"
```

# 6. Important experimental rules

1. Do not tune hyperparameters or thresholds on Tiny-GenImage official validation or X-AIGD `labeled_test`.
2. Use the same baseline settings across the four Stage-1 architectures for the primary comparison.
3. Keep Midjourney and Wukong excluded from Stage-1 training.
4. Do not add aggressive colour/texture augmentation because those may modify the forensic cues being measured.
5. Treat any later training-from-scratch run as an optional extra experiment, not a requirement.
6. Keep the CV system responsible for the forensic decision/evidence; Qwen remains an optional language-only layer.

# 7. What to save after each run

For collaboration/review, retain:

- ClearML task link/name
- checkpoint `.pt`
- `outputs/stage1/<run>/history.csv`
- `outputs/stage1/<run>/summary.json`
- final evaluation JSON/CSV

For the first smoke tests, the checkpoint itself does not need to be uploaded here unless an error requires inspection. The notebook/terminal output plus the generated summary files are enough.
