"""scripts/summarize_robustness.py on synthetic result fixtures (no inference, no dataset)."""

import csv
import importlib.util
import json
import math
from pathlib import Path

import pytest

from src.evaluation.perturbations import PROTOCOL_CONDITIONS

_spec = importlib.util.spec_from_file_location(
    "summarize_robustness", Path(__file__).resolve().parents[1] / "scripts" / "summarize_robustness.py"
)
summ = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(summ)

GENS = summ.GENERATORS


def _split(tn, fp, fn, tp, auroc):
    m = summ.cm_metrics(tn, fp, fn, tp)
    return {
        "support": tn + fp + fn + tp,
        "positives": fn + tp,
        "negatives": tn + fp,
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "tp": tp,
        "auroc": auroc,
        # Like sklearn with zero_division=0: undefined values are stored as 0.
        **{k: (0.0 if m[k] is None else m[k]) for k in ("accuracy", "precision", "recall", "f1")},
    }


def make_result(spec, real_fp=100, detected=None, aurocs=(0.95, 0.97, 0.88)):
    detected = detected or {g: 400 for g in GENS}
    tn = 3500 - real_fp
    tp_all = sum(detected.values())
    tp_seen = sum(v for g, v in detected.items() if g not in summ.HELDOUT)
    tp_held = tp_all - tp_seen
    return {
        "model": "deit_tiny",
        "threshold": summ.THRESHOLD,
        "perturbation": {"spec": spec, "seed": 42},
        "splits": {
            "overall": _split(tn, real_fp, 3500 - tp_all, tp_all, aurocs[0]),
            "seen": _split(tn, real_fp, 2500 - tp_seen, tp_seen, aurocs[1]),
            "unseen": _split(tn, real_fp, 1000 - tp_held, tp_held, aurocs[2]),
        },
        "per_generator": [
            {
                "generator": g,
                "is_holdout": g in summ.HELDOUT,
                "fake_samples": 500,
                "fake_detection_rate": detected[g] / 500,
            }
            for g in GENS
        ],
    }


def test_cm_metrics_and_undefined_values():
    m = summ.cm_metrics(tn=90, fp=10, fn=20, tp=80)
    assert m["accuracy"] == pytest.approx(170 / 200)
    assert m["precision"] == pytest.approx(80 / 90)
    assert m["recall"] == pytest.approx(0.8)
    assert m["f1"] == pytest.approx(160 / 190)
    assert m["fpr"] == pytest.approx(0.1)
    none_predicted_fake = summ.cm_metrics(tn=100, fp=0, fn=50, tp=0)
    assert none_predicted_fake["precision"] is None and none_predicted_fake["f1"] is None
    assert none_predicted_fake["recall"] == 0.0


def test_valid_fixture_passes_validation():
    assert summ.validate("jpeg_q90", "jpeg:90", make_result("jpeg:90")) == []


@pytest.mark.parametrize(
    ("mutate", "expected"),
    [
        (lambda r: r["perturbation"].update(spec="jpeg:70"), "perturbation spec"),
        (lambda r: r.update(threshold=0.5), "threshold"),
        (lambda r: r["splits"]["overall"].update(support=6999), "counts"),
        (lambda r: r["splits"]["seen"].update(tp=r["splits"]["seen"]["tp"] + 1), "confusion matrix"),
        (lambda r: r["splits"]["unseen"].update(auroc=float("nan")), "not finite"),
        (lambda r: r["splits"]["overall"].pop("f1"), "f1 missing"),
        (lambda r: r["per_generator"].pop(), "per-generator rows"),
        (lambda r: r["per_generator"][0].update(fake_detection_rate=0.1), "per-generator detections"),
        (lambda r: r["splits"]["unseen"].update(fp=101, tn=3399), "real-image counts"),
    ],
)
def test_validation_catches_inconsistent_results(mutate, expected):
    result = make_result("jpeg:90")
    mutate(result)
    problems = summ.validate("jpeg_q90", "jpeg:90", result)
    assert any(expected in p for p in problems), problems


def test_deltas_auroc_absolute_rates_percentage_points():
    clean = summ.summarise_condition("clean", "none", make_result("none", real_fp=100, aurocs=(0.95, 0.97, 0.88)))
    worse_det = {g: 400 for g in GENS} | {"Midjourney": 300}
    cond = summ.summarise_condition(
        "blur_r2.0", "blur:2.0", make_result("blur:2.0", real_fp=275, detected=worse_det, aurocs=(0.90, 0.96, 0.80))
    )
    rows = [clean, cond]
    summ.add_deltas(rows)
    assert cond["d_overall_auroc_abs"] == pytest.approx(-0.05)
    assert cond["d_heldout_auroc_abs"] == pytest.approx(-0.08)
    assert cond["d_real_fpr_pp"] == pytest.approx(5.0)  # 100/3500 -> 275/3500 = +5 pp
    assert cond["d_det_Midjourney_pp"] == pytest.approx(-20.0)  # 80% -> 60%
    assert cond["d_det_ADM_pp"] == pytest.approx(0.0)
    expected_acc = (3225 + 2700) / 7000 - (3400 + 2800) / 7000
    assert cond["d_overall_accuracy_pp"] == pytest.approx(100 * expected_acc)
    assert clean["d_overall_auroc_abs"] == 0.0 and clean["kind"] == "clean"
    assert (cond["kind"], cond["strength"]) == ("blur", "2.0")


def test_undefined_precision_propagates_to_delta():
    rows = [
        summ.summarise_condition("clean", "none", make_result("none")),
        summ.summarise_condition(
            "noise_s0.05", "noise:0.05", make_result("noise:0.05", real_fp=0, detected={g: 0 for g in GENS})
        ),
    ]
    summ.add_deltas(rows)
    assert rows[1]["overall_precision"] is None and rows[1]["d_overall_precision_pp"] is None
    assert rows[1]["overall_recall"] == 0.0


def test_compare_to_baseline():
    base = make_result("none")
    same = summ.compare_to_baseline(make_result("none"), base)
    assert same["reproduces_baseline"] and same["max_abs_auroc_difference"] == 0.0
    shifted = make_result("none", aurocs=(0.95 + 2e-6, 0.97, 0.88))
    assert not summ.compare_to_baseline(shifted, base)["reproduces_baseline"]
    flipped = make_result("none", real_fp=101)
    assert not summ.compare_to_baseline(flipped, base)["identical_confusion_matrices"]


def _write_matrix(root, overrides=None):
    overrides = overrides or {}
    for cid, spec in PROTOCOL_CONDITIONS.items():
        d = root / cid / "deit_tiny"
        d.mkdir(parents=True)
        result = overrides.get(cid) or make_result(spec)
        (d / "final_evaluation.json").write_text(json.dumps(result))


def test_end_to_end_writes_csv_markdown_and_validation(tmp_path):
    root = tmp_path / "stage1"
    _write_matrix(root, {"noise_s0.05": make_result("noise:0.05", real_fp=0, detected={g: 0 for g in GENS})})
    baseline = tmp_path / "baseline.json"
    baseline.write_text(json.dumps(make_result("none")))
    assert summ.main(["--root", str(root), "--baseline", str(baseline)]) == 0

    with open(root / "summary.csv", newline="") as fh:
        rows = list(csv.DictReader(fh))
    assert [r["condition"] for r in rows] == list(PROTOCOL_CONDITIONS)
    noise = next(r for r in rows if r["condition"] == "noise_s0.05")
    assert noise["overall_precision"] == ""  # undefined, not 0
    assert math.isclose(float(noise["d_det_ADM_pp"]), -80.0)
    md = (root / "summary.md").read_text()
    assert "undefined" in md and "percentage points" in md and "absolute difference" in md
    report = json.loads((root / "validation.json").read_text())
    assert report["conditions_valid"] == 15 and report["clean_vs_baseline"]["reproduces_baseline"]
    assert "overall_precision" in report["undefined_metrics"]["noise_s0.05"]


def test_end_to_end_refuses_incomplete_matrix(tmp_path):
    root = tmp_path / "stage1"
    _write_matrix(root)
    (root / "blur_r1.0" / "deit_tiny" / "final_evaluation.json").unlink()
    baseline = tmp_path / "baseline.json"
    baseline.write_text(json.dumps(make_result("none")))
    assert summ.main(["--root", str(root), "--baseline", str(baseline)]) == 1
    assert not (root / "summary.csv").exists()
