"""Stage 2 evidence metrics used alongside src/evaluation/metrics.py (docs/STAGE2_EVALUATION_PROTOCOL.md).

Inputs follow the evaluator: artifact_true/prob are [N, C]; patch_true/prob are [N, C, G, G], where
patch_true is the area fraction of each grid cell covered by an annotated polygon. A cell counts
as ground-truth positive when that fraction is > 0, as in the training code and
localization_metrics. Undefined values (zero denominator, or no positive examples) are None,
never 0.
"""

from __future__ import annotations

import numpy as np
from sklearn.metrics import average_precision_score


def _ap(y_true, y_score):
    y_true = np.asarray(y_true).ravel().astype(np.uint8)
    if y_true.sum() == 0:
        return None  # AP is undefined without positive cells
    return float(average_precision_score(y_true, np.asarray(y_score).ravel()))


def _ratio(num, den):
    return float(num) / float(den) if den else None


def global_spatial_ap(patch_true, patch_prob):
    """The training script's val_global_spatial_ap: AP over every cell of every category map."""
    return _ap(np.asarray(patch_true) > 0, patch_prob)


def present_artifact_ap(patch_true, patch_prob, artifact_true):
    """Reconstructed: AP over the cells of (image, category) maps whose category is annotated."""
    present = np.asarray(artifact_true).astype(bool)
    gt = (np.asarray(patch_true) > 0)[present]
    return _ap(gt, np.asarray(patch_prob)[present])


def pooled_map_metrics(patch_true, patch_prob, threshold):
    """Reconstructed 'all-map' metrics: all cells of all category maps pooled, at one threshold."""
    gt = np.asarray(patch_true) > 0
    pred = np.asarray(patch_prob) >= threshold
    tp = int(np.logical_and(gt, pred).sum())
    fp = int(np.logical_and(~gt, pred).sum())
    fn = int(np.logical_and(gt, ~pred).sum())
    precision, recall = _ratio(tp, tp + fp), _ratio(tp, tp + fn)
    return {
        "threshold": float(threshold),
        "precision": precision,
        "recall": recall,
        "f1": _ratio(2 * tp, 2 * tp + fp + fn) if precision is not None and recall is not None else None,
        "iou": _ratio(tp, tp + fp + fn),
        "predicted_fraction": float(pred.mean()),
        "ground_truth_fraction": float(gt.mean()),
        "cells": int(gt.size),
    }


def per_category_table(artifact_true, artifact_prob, patch_true, patch_prob, thresholds, labels, loc_per_class):
    """Per-category counts and metrics with undefined values as None.

    loc_per_class is localization_metrics(...)["per_class"]; its zeros for categories without
    any annotated map are replaced by None here.
    """
    artifact_true = np.asarray(artifact_true).astype(int)
    artifact_prob = np.asarray(artifact_prob)
    pred = (artifact_prob >= np.asarray(thresholds)[None, :]).astype(int)
    rows = []
    for c, label in enumerate(labels):
        y, p = artifact_true[:, c], pred[:, c]
        tp, fp, fn = int((y & p).sum()), int(((1 - y) & p).sum()), int((y & (1 - p)).sum())
        precision, recall = _ratio(tp, tp + fp), _ratio(tp, tp + fn)
        f1 = _ratio(2 * tp, 2 * tp + fp + fn) if precision is not None and recall is not None else None
        loc = loc_per_class[c]
        has_maps = loc["evaluated_instances"] > 0
        rows.append(
            {
                "artifact": label,
                "threshold": float(thresholds[c]),
                "support": int(y.sum()),
                "predicted_positive": int(p.sum()),
                "precision": precision,
                "recall": recall,
                "f1": f1,
                "classification_ap": _ap(y, artifact_prob[:, c]),
                "spatial_ap": global_spatial_ap(np.asarray(patch_true)[:, c], np.asarray(patch_prob)[:, c]),
                "present_artifact_ap": present_artifact_ap(
                    np.asarray(patch_true)[:, c : c + 1],
                    np.asarray(patch_prob)[:, c : c + 1],
                    artifact_true[:, c : c + 1],
                ),
                "localization_instances": int(loc["evaluated_instances"]),
                "mean_iou": loc["mean_iou"] if has_maps else None,
                "mean_pixel_f1": loc["mean_pixel_f1"] if has_maps else None,
                "pointing_accuracy": loc["pointing_accuracy"] if has_maps else None,
            }
        )
    return rows
