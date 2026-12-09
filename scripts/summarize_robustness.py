"""Summarise a completed Stage 1 robustness matrix from saved results (no inference).

Reads outputs/robustness/stage1/<condition_id>/deit_tiny/final_evaluation.json for every
condition in PROTOCOL_CONDITIONS (docs/ROBUSTNESS_PROTOCOL.md), validates counts and
consistency, and writes summary.csv, summary.md and validation.json.

Fixed-threshold metrics are recomputed from the saved confusion matrices and checked against
the stored values. A metric whose denominator is zero is reported as undefined (empty in CSV),
not as 0. AUROC changes are absolute differences; rate changes are percentage points.

Usage: python scripts/summarize_robustness.py [--root outputs/robustness/stage1]
       [--baseline outputs/baseline_reproduction/deit_tiny/final_evaluation.json]
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.evaluation.perturbations import PROTOCOL_CONDITIONS  # noqa: E402

SUBSETS = {"overall": "overall", "seen": "seen", "heldout": "unseen"}
EXPECTED = {  # support, positives (fake), negatives (real)
    "overall": (7000, 3500, 3500),
    "seen": (6000, 2500, 3500),
    "unseen": (4500, 1000, 3500),
}
GENERATORS = ["ADM", "BigGAN", "GLIDE", "Midjourney", "SD15", "VQDM", "Wukong"]
HELDOUT = {"Midjourney", "Wukong"}
FAKES_PER_GENERATOR = 500
THRESHOLD = 0.5141081809997559
RATE_METRICS = ("accuracy", "precision", "recall", "f1")
TOL = 1e-12


def ratio(num: int, den: int) -> float | None:
    return num / den if den else None


def cm_metrics(tn: int, fp: int, fn: int, tp: int) -> dict:
    """Fixed-threshold metrics from a confusion matrix; None where undefined."""
    precision = ratio(tp, tp + fp)
    recall = ratio(tp, tp + fn)
    f1 = None if precision is None or recall is None else ratio(2 * tp, 2 * tp + fp + fn)
    return {
        "accuracy": ratio(tp + tn, tn + fp + fn + tp),
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "fpr": ratio(fp, fp + tn),
    }


def diff(a: float | None, b: float | None, scale: float = 1.0) -> float | None:
    if a is None or b is None:
        return None
    return (a - b) * scale


def condition_parts(spec: str) -> tuple[str, str]:
    if spec == "none":
        return "clean", ""
    kind, _, value = spec.partition(":")
    return kind, value


def validate(cid: str, spec: str, result: dict) -> list[str]:
    """Return a list of problems (empty if the result is complete and consistent)."""
    problems = []
    p = result.get("perturbation") or {}
    if p.get("spec") != spec:
        problems.append(f"perturbation spec {p.get('spec')!r} != protocol {spec!r}")
    if p.get("seed") != 42:
        problems.append(f"seed {p.get('seed')!r} != 42")
    if result.get("threshold") != THRESHOLD:
        problems.append(f"threshold {result.get('threshold')!r} != {THRESHOLD}")
    for key, (n, pos, neg) in EXPECTED.items():
        s = result["splits"].get(key)
        if s is None:
            problems.append(f"{key}: missing")
            continue
        if (s["support"], s["positives"], s["negatives"]) != (n, pos, neg):
            problems.append(f"{key}: counts {(s['support'], s['positives'], s['negatives'])} != {(n, pos, neg)}")
        if s["tn"] + s["fp"] + s["fn"] + s["tp"] != n:
            problems.append(f"{key}: confusion matrix total != {n}")
        if s["tn"] + s["fp"] != neg or s["fn"] + s["tp"] != pos:
            problems.append(f"{key}: confusion matrix rows don't match class counts")
        for metric in ("auroc", "accuracy", "precision", "recall", "f1"):
            value = s.get(metric)
            if value is None or not math.isfinite(value):
                problems.append(f"{key}: {metric} missing or not finite ({value!r})")
        recomputed = cm_metrics(s["tn"], s["fp"], s["fn"], s["tp"])
        for metric in RATE_METRICS:
            r = recomputed[metric]
            stored = s.get(metric)
            # sklearn stores 0 for undefined precision/F1 (zero_division=0); only defined values are compared.
            if r is not None and stored is not None and abs(r - stored) > 1e-9:
                problems.append(f"{key}: stored {metric} {stored} != recomputed {r}")
    real = [result["splits"][k] for k in EXPECTED if k in result["splits"]]
    if len({(s["tn"], s["fp"]) for s in real}) > 1:
        problems.append("real-image counts (TN, FP) differ between subsets that share the same real images")
    gens = {g["generator"]: g for g in result.get("per_generator", [])}
    if sorted(gens) != sorted(GENERATORS):
        problems.append(f"per-generator rows {sorted(gens)} != {sorted(GENERATORS)}")
    else:
        for name, g in gens.items():
            if g["fake_samples"] != FAKES_PER_GENERATOR:
                problems.append(f"{name}: {g['fake_samples']} fakes != {FAKES_PER_GENERATOR}")
            if bool(g["is_holdout"]) != (name in HELDOUT):
                problems.append(f"{name}: is_holdout flag wrong")
        overall = result["splits"].get("overall")
        if overall is not None:
            detected = sum(round(g["fake_detection_rate"] * g["fake_samples"]) for g in gens.values())
            if detected != overall["tp"]:
                problems.append(f"per-generator detections {detected} != overall TP {overall['tp']}")
    return problems


def summarise_condition(cid: str, spec: str, result: dict) -> dict:
    kind, strength = condition_parts(spec)
    row = {"condition": cid, "kind": kind, "strength": strength, "spec": spec}
    for label, key in SUBSETS.items():
        s = result["splits"][key]
        m = cm_metrics(s["tn"], s["fp"], s["fn"], s["tp"])
        row[f"{label}_auroc"] = s["auroc"]
        for metric in RATE_METRICS:
            row[f"{label}_{metric}"] = m[metric]
        row[f"{label}_tn_fp_fn_tp"] = f"{s['tn']}/{s['fp']}/{s['fn']}/{s['tp']}"
    o = result["splits"]["overall"]
    row["real_fpr"] = ratio(o["fp"], o["fp"] + o["tn"])
    row["real_n"] = o["tn"] + o["fp"]
    gens = {g["generator"]: g for g in result["per_generator"]}
    for name in GENERATORS:
        row[f"det_{name}"] = gens[name]["fake_detection_rate"]
    return row


def add_deltas(rows: list[dict]) -> None:
    """Changes relative to this matrix's clean control: AUROC absolute, rates in percentage points."""
    clean = next(r for r in rows if r["condition"] == "clean")
    for r in rows:
        for label in SUBSETS:
            r[f"d_{label}_auroc_abs"] = diff(r[f"{label}_auroc"], clean[f"{label}_auroc"])
            for metric in RATE_METRICS:
                r[f"d_{label}_{metric}_pp"] = diff(r[f"{label}_{metric}"], clean[f"{label}_{metric}"], 100.0)
        r["d_real_fpr_pp"] = diff(r["real_fpr"], clean["real_fpr"], 100.0)
        for name in GENERATORS:
            r[f"d_det_{name}_pp"] = diff(r[f"det_{name}"], clean[f"det_{name}"], 100.0)


def compare_to_baseline(clean: dict, baseline: dict) -> dict:
    out = {"identical_confusion_matrices": True, "max_abs_auroc_difference": 0.0, "per_subset": {}}
    for key in EXPECTED:
        a, b = clean["splits"][key], baseline["splits"][key]
        same_cm = [a[k] for k in ("tn", "fp", "fn", "tp")] == [b[k] for k in ("tn", "fp", "fn", "tp")]
        d = abs(a["auroc"] - b["auroc"])
        out["per_subset"][key] = {"identical_confusion_matrix": same_cm, "abs_auroc_difference": d}
        out["identical_confusion_matrices"] &= same_cm
        out["max_abs_auroc_difference"] = max(out["max_abs_auroc_difference"], d)
    out["reproduces_baseline"] = out["identical_confusion_matrices"] and out["max_abs_auroc_difference"] <= 1e-6
    return out


def _fmt(value, kind):
    if value is None:
        return "undefined"
    if kind == "auroc":
        return f"{value:.4f}"
    if kind == "dauroc":
        return f"{value:+.4f}"
    if kind == "pct":
        return f"{100 * value:.1f}"
    if kind == "pp":
        return f"{value:+.1f}"
    return str(value)


def markdown(rows: list[dict], baseline_check: dict) -> str:
    lines = [
        "# Stage 1 robustness matrix: summary",
        "",
        "Generated by `scripts/summarize_robustness.py` from the saved results; protocol in "
        "[docs/ROBUSTNESS_PROTOCOL.md](../../../docs/ROBUSTNESS_PROTOCOL.md). Fixed threshold 0.5141081809997559. "
        "**Δ AUROC** is an absolute difference from this matrix's `clean` control; **Δ** of rates "
        "(accuracy, precision, recall, F1, false-positive and detection rates) is in **percentage points (pp)**. "
        "Rates are shown in %. Descriptive point estimates only: no significance testing.",
        "",
        f"Clean control vs the reproduced baseline: identical confusion matrices "
        f"**{baseline_check['identical_confusion_matrices']}**, max |Δ AUROC| "
        f"{baseline_check['max_abs_auroc_difference']:.1e}, reproduces baseline "
        f"**{baseline_check['reproduces_baseline']}**.",
        "",
        "## Ranking quality (AUROC) and real-image false positives",
        "",
        "| Condition | Overall AUROC | Δ | Seen AUROC | Δ | Held-out AUROC | Δ | Real FPR % (n=3,500) | Δ pp |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(
            f"| `{r['condition']}` | {_fmt(r['overall_auroc'], 'auroc')} | {_fmt(r['d_overall_auroc_abs'], 'dauroc')} "
            f"| {_fmt(r['seen_auroc'], 'auroc')} | {_fmt(r['d_seen_auroc_abs'], 'dauroc')} "
            f"| {_fmt(r['heldout_auroc'], 'auroc')} | {_fmt(r['d_heldout_auroc_abs'], 'dauroc')} "
            f"| {_fmt(r['real_fpr'], 'pct')} | {_fmt(r['d_real_fpr_pp'], 'pp')} |"
        )
    for label, title in (
        ("overall", "Overall (7,000)"),
        ("seen", "Seen generators (6,000)"),
        ("heldout", "Held-out generators (4,500)"),
    ):
        lines += [
            "",
            f"## Fixed-threshold metrics: {title}",
            "",
            "| Condition | Accuracy % | Δ pp | Precision % | Δ pp | Recall % | Δ pp | F1 % | Δ pp | TN/FP/FN/TP |",
            "|---|---|---|---|---|---|---|---|---|---|",
        ]
        for r in rows:
            cells = []
            for metric in RATE_METRICS:
                cells += [_fmt(r[f"{label}_{metric}"], "pct"), _fmt(r[f"d_{label}_{metric}_pp"], "pp")]
            lines.append(f"| `{r['condition']}` | " + " | ".join(cells) + f" | {r[f'{label}_tn_fp_fn_tp']} |")
    lines += [
        "",
        "## Per-generator fake-detection rate % (500 fakes each; Δ pp vs clean)",
        "",
        "| Condition | " + " | ".join(f"{g}{' (held-out)' if g in HELDOUT else ''}" for g in GENERATORS) + " |",
        "|---|" + "---|" * len(GENERATORS),
    ]
    for r in rows:
        cells = [f"{_fmt(r[f'det_{g}'], 'pct')} ({_fmt(r[f'd_det_{g}_pp'], 'pp')})" for g in GENERATORS]
        lines.append(f"| `{r['condition']}` | " + " | ".join(cells) + " |")
    lines.append("")
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", default="outputs/robustness/stage1")
    ap.add_argument("--baseline", default="outputs/baseline_reproduction/deit_tiny/final_evaluation.json")
    args = ap.parse_args(argv)
    root = Path(args.root)

    rows, problems = [], {}
    for cid, spec in PROTOCOL_CONDITIONS.items():
        path = root / cid / "deit_tiny" / "final_evaluation.json"
        if not path.exists():
            problems[cid] = ["result missing"]
            continue
        result = json.loads(path.read_text())
        issues = validate(cid, spec, result)
        if issues:
            problems[cid] = issues
            continue
        rows.append(summarise_condition(cid, spec, result))
        if cid == "clean":
            clean_result = result

    report = {"conditions_expected": len(PROTOCOL_CONDITIONS), "conditions_valid": len(rows), "problems": problems}
    if problems:
        print(json.dumps(report, indent=2))
        return 1

    add_deltas(rows)
    baseline_check = compare_to_baseline(clean_result, json.loads(Path(args.baseline).read_text()))
    report["clean_vs_baseline"] = baseline_check
    undefined = {r["condition"]: [k for k, v in r.items() if v is None and not k.startswith("d_")] for r in rows}
    report["undefined_metrics"] = {k: v for k, v in undefined.items() if v}

    with open(root / "summary.csv", "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        for r in rows:
            writer.writerow({k: ("" if v is None else v) for k, v in r.items()})
    (root / "summary.md").write_text(markdown(rows, baseline_check))
    (root / "validation.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    return 0 if baseline_check["reproduces_baseline"] else 2


if __name__ == "__main__":
    sys.exit(main())
