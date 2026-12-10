"""Stage 2 evaluation: metric calculations, mask alignment, empty masks and split reconstruction.

Synthetic fixtures only. Loader tests need the research dependencies (datasets, pyarrow) and
are skipped where they aren't installed, such as the deployment-image CI job.
"""

import numpy as np
import pytest

pytest.importorskip("sklearn")
from sklearn.metrics import average_precision_score  # noqa: E402

from src.evaluation.evidence_metrics import (  # noqa: E402
    global_spatial_ap,
    per_category_table,
    pooled_map_metrics,
    present_artifact_ap,
)
from src.evaluation.metrics import localization_metrics  # noqa: E402

LABELS = ["a", "b", "c"]


def _maps():
    """2 images x 3 categories x 2x2 grid. Category c is never annotated."""
    patch_true = np.zeros((2, 3, 2, 2))
    patch_true[0, 0, 0, 0] = 0.4  # partial coverage still counts as a positive cell
    patch_true[1, 1, 1, 1] = 1.0
    patch_prob = np.full((2, 3, 2, 2), 0.05)
    patch_prob[0, 0, 0, 0] = 0.9  # hit
    patch_prob[0, 0, 1, 1] = 0.6  # false positive
    patch_prob[1, 1, 0, 0] = 0.8  # peak in the wrong cell
    patch_prob[1, 1, 1, 1] = 0.3
    artifact_true = np.array([[1, 0, 0], [0, 1, 0]])
    return patch_true, patch_prob, artifact_true


def test_global_spatial_ap_matches_training_formula():
    patch_true, patch_prob, _ = _maps()
    expected = average_precision_score((patch_true > 0).astype(np.uint8).ravel(), patch_prob.ravel())
    assert global_spatial_ap(patch_true, patch_prob) == pytest.approx(expected)


def test_ap_is_undefined_without_positive_cells():
    assert global_spatial_ap(np.zeros((1, 1, 2, 2)), np.full((1, 1, 2, 2), 0.5)) is None


def test_present_artifact_ap_uses_only_annotated_maps():
    patch_true, patch_prob, artifact_true = _maps()
    # Present maps: (image 0, a) and (image 1, b) -> 8 cells, 2 positive.
    gt = np.concatenate([(patch_true[0, 0] > 0).ravel(), (patch_true[1, 1] > 0).ravel()])
    score = np.concatenate([patch_prob[0, 0].ravel(), patch_prob[1, 1].ravel()])
    expected = average_precision_score(gt, score)
    assert present_artifact_ap(patch_true, patch_prob, artifact_true) == pytest.approx(expected)


def test_pooled_map_metrics_by_hand():
    patch_true, patch_prob, _ = _maps()
    m = pooled_map_metrics(patch_true, patch_prob, threshold=0.5)
    # Predicted cells: (0,a,0,0) hit, (0,a,1,1) FP, (1,b,0,0) FP. GT cells: 2. TP 1, FP 2, FN 1.
    assert m["precision"] == pytest.approx(1 / 3)
    assert m["recall"] == pytest.approx(1 / 2)
    assert m["f1"] == pytest.approx(2 / 5)
    assert m["iou"] == pytest.approx(1 / 4)
    assert m["predicted_fraction"] == pytest.approx(3 / 24)
    assert m["ground_truth_fraction"] == pytest.approx(2 / 24)
    empty = pooled_map_metrics(np.zeros((1, 1, 2, 2)), np.zeros((1, 1, 2, 2)), 0.5)
    assert empty["precision"] is None and empty["recall"] is None and empty["f1"] is None


def test_localization_skips_empty_masks_and_per_category_marks_them_undefined():
    patch_true, patch_prob, artifact_true = _maps()
    loc = localization_metrics(patch_true, patch_prob, threshold=0.5)
    assert loc["evaluated_artifact_instances"] == 2  # only maps with an annotated cell
    assert loc["pointing_accuracy"] == pytest.approx(0.5)  # image 0 hit, image 1 peak missed
    assert loc["per_class"][2]["evaluated_instances"] == 0
    assert loc["per_class"][2]["mean_iou"] == 0.0  # existing function substitutes 0 ...

    artifact_prob = np.array([[0.9, 0.2, 0.1], [0.4, 0.7, 0.2]])
    rows = per_category_table(
        artifact_true, artifact_prob, patch_true, patch_prob, [0.5, 0.5, 0.5], LABELS, loc["per_class"]
    )
    c = rows[2]
    assert c["support"] == 0 and c["predicted_positive"] == 0
    # ... which the table reports as undefined instead.
    assert c["precision"] is None and c["recall"] is None and c["f1"] is None
    assert c["mean_iou"] is None and c["pointing_accuracy"] is None and c["spatial_ap"] is None
    a = rows[0]
    assert (a["support"], a["predicted_positive"], a["precision"], a["recall"], a["f1"]) == (1, 1, 1.0, 1.0, 1.0)
    assert a["pointing_accuracy"] == 1.0 and a["localization_instances"] == 1
    b = rows[1]
    assert b["pointing_accuracy"] == 0.0  # defined, genuinely zero


# --- dataset-level fixtures ----------------------------------------------------------------


@pytest.fixture
def xaigd():
    pytest.importorskip("datasets")
    from src.datasets import xaigd

    return xaigd


def _ann(label, points):
    return {"label": label, "points": points}


def test_masks_align_with_the_resized_image(xaigd):
    from PIL import Image

    ds = xaigd.XAIGDEvidenceDataset([], patch_grid=14)
    # Non-square image: the detector stretches it to 224x224, so masks are pooled per axis.
    image = Image.new("RGB", (280, 140))
    right_half = [[140, 0], [280, 0], [280, 140], [140, 140]]
    target, maps = ds._build_masks(image, [_ann("low-level-texture", right_half)])
    idx = xaigd.ARTIFACT_TO_INDEX["low-level-texture"]
    assert target.tolist() == [1.0 if i == idx else 0.0 for i in range(7)]
    m = maps[idx].numpy()
    assert m.shape == (14, 14)
    assert np.allclose(m[:, 7:], 1.0) and np.allclose(m[:, :7], 0.0)
    assert np.allclose(maps.sum(dim=(1, 2)).numpy()[np.arange(7) != idx], 0.0)


def test_partial_cell_coverage_and_ignored_annotations(xaigd):
    from PIL import Image

    ds = xaigd.XAIGDEvidenceDataset([], patch_grid=14)
    image = Image.new("RGB", (140, 140))  # 10x10 pixels per cell
    small = [[0, 0], [4, 0], [4, 9], [0, 9]]  # covers part of cell (0, 0)
    annotations = [
        _ann("low-level-edge_shape", small),
        _ann("low-level-color", [[0, 0], [10, 10]]),  # < 3 points: ignored
        _ann("not-a-category", [[0, 0], [50, 0], [50, 50]]),  # unknown label: ignored
        "malformed",
    ]
    target, maps = ds._build_masks(image, annotations)
    edge = xaigd.ARTIFACT_TO_INDEX["low-level-edge_shape"]
    colour = xaigd.ARTIFACT_TO_INDEX["low-level-color"]
    assert target[edge] == 1.0 and target[colour] == 0.0 and target.sum() == 1.0
    assert 0.0 < maps[edge, 0, 0] < 1.0 and float(maps[edge].sum()) == pytest.approx(float(maps[edge, 0, 0]))


def test_no_annotations_give_empty_targets(xaigd):
    from PIL import Image

    target, maps = xaigd.XAIGDEvidenceDataset([], patch_grid=14)._build_masks(Image.new("RGB", (64, 48)), [])
    assert float(target.sum()) == 0.0 and float(maps.sum()) == 0.0


def _write_labeled_train(directory, n_images=90, n_uids=60):
    from io import BytesIO

    import pyarrow as pa
    import pyarrow.parquet as pq
    from PIL import Image

    rng = np.random.default_rng(0)
    labels_all = list(xaigd_labels())
    rows = {"image": [], "uid": [], "generator": [], "labels": []}
    for i in range(n_images):
        buf = BytesIO()
        Image.new("RGB", (32, 32), (i % 256, 0, 0)).save(buf, format="PNG")
        k = int(rng.integers(1, 3))
        chosen = rng.choice(len(labels_all), size=k, replace=False)
        rows["image"].append({"bytes": buf.getvalue(), "path": None})
        rows["uid"].append(f"uid-{i % n_uids}")  # some UIDs have two images
        rows["generator"].append("synthetic")
        rows["labels"].append([_ann(labels_all[j], [[0, 0], [16, 0], [16, 16]]) for j in chosen])
    data = directory / "data"
    data.mkdir()
    pq.write_table(pa.table(rows), data / "labeled_train-00000-of-00001.parquet")
    pq.write_table(pa.table({k: v[:5] for k, v in rows.items()}), data / "labeled_test-00000-of-00001.parquet")


def xaigd_labels():
    from src.constants import ARTIFACT_LABELS

    return ARTIFACT_LABELS


def test_split_reconstruction_is_grouped_and_deterministic(xaigd, tmp_path):
    _write_labeled_train(tmp_path)
    a_train, a_val, a_info = xaigd.split_labeled_train(local_dir=tmp_path, cache_dir=tmp_path / "c1")
    b_train, b_val, b_info = xaigd.split_labeled_train(local_dir=tmp_path, cache_dir=tmp_path / "c2")
    a_tu, a_vu = list(a_train.ds["uid"]), list(a_val.ds["uid"])
    assert len(a_tu) + len(a_vu) == 90
    assert set(a_tu).isdisjoint(a_vu)  # images sharing a UID never straddle the split
    assert 0.10 <= len(a_vu) / 90 <= 0.20
    assert a_vu == list(b_val.ds["uid"]) and a_tu == list(b_train.ds["uid"])  # same seed, same split
    assert a_info["split_method"] == "uid_group_shuffle_balanced"
    other = xaigd.split_labeled_train(seed=7, local_dir=tmp_path, cache_dir=tmp_path / "c3")[1]
    assert list(other.ds["uid"]) != a_vu  # the seed matters


# --- evaluator CLI ---------------------------------------------------------------------------


@pytest.fixture
def evaluator():
    pytest.importorskip("datasets")
    from src.evaluation import evaluate_evidence

    return evaluate_evidence


def test_cli_defaults_keep_the_test_split(evaluator, monkeypatch):
    monkeypatch.setattr("sys.argv", ["evaluate_evidence", "--checkpoint", "x.pt"])
    args = evaluator.parse_args()
    assert (args.split, args.val_fraction, args.seed, args.predictions_out) == ("test", 0.15, 42, None)


def test_refuses_to_overwrite(evaluator, monkeypatch, tmp_path):
    (tmp_path / "final_evidence_evaluation.json").write_text("{}")
    monkeypatch.setattr("sys.argv", ["evaluate_evidence", "--checkpoint", "missing.pt", "--results-dir", str(tmp_path)])
    with pytest.raises(FileExistsError, match="refusing to overwrite"):
        evaluator.main(evaluator.parse_args())
    assert (tmp_path / "final_evidence_evaluation.json").read_text() == "{}"
