"""User-facing wording of the generated report: scores, not probabilities; flags, not certainty."""

from src.inference.evidence_quality import summarize_evidence
from src.vlm.report_builder import build_forensic_report


def cv_result(probability, flagged=True, regions=1):
    names = ["Edge / shape inconsistency"]
    return {
        "ai_probability": probability,
        "auth_threshold": 0.5141081809997559,
        "is_ai_generated": probability >= 0.5141081809997559,
        "strongest_artifact": names[0],
        "strongest_artifact_probability": 0.62,
        "artifact_detected": {names[0]: flagged},
        "regions": [object()] * regions,
    }


def test_verdict_labels_follow_the_unchanged_threshold_rule():
    assert build_forensic_report(cv_result(0.5141081809997559))["verdict"] == "Flagged as AI-generated"
    assert build_forensic_report(cv_result(0.51410))["verdict"] == "Not flagged as AI-generated"


def test_report_uses_score_wording_and_keeps_numbers():
    out = build_forensic_report(cv_result(0.9669132828712463))
    text = out["report"]
    assert "AI-generated model score: 0.9669" in text and "threshold: 0.5141" in text
    assert "Category score: 0.6200" in text
    assert "not a calibrated probability" in text and "does not establish that the image is authentic" in text
    assert "do not explain the Stage 1 detector's decision" in text and "14 x 14" in text
    assert "evidence view establishes image origin" in text
    for banned in ("AI probability", "Category probability", "Authentic", "its explanation"):
        assert banned not in text
    # Machine-readable fields and values are unchanged.
    assert out["ai_probability"] == 0.9669132828712463 and out["artifact_probability"] == 0.62


def test_not_flagged_with_stage2_flag_note():
    text = build_forensic_report(cv_result(0.07837976515293121))["report"]
    assert "Stage 1 does not flag the image as AI-generated even though Stage 2 flags" in text


def test_evidence_summary_wording():
    import numpy as np

    cv = cv_result(0.07837976515293121)
    cv.update(
        patch_probabilities=np.zeros((7, 14, 14), dtype=np.float32),
        localization_threshold=0.14,
        artifact_detected={},
        strongest_artifact="Edge / shape inconsistency",
    )
    summary = summarize_evidence(cv)["summary"]
    assert "does not flag the image as AI-generated" in summary
    assert "authentic" not in summary.lower()
