"""Reconstruct the original X-AIGD Stage 2 split and report counts and UID overlaps (no model).

Uses src.datasets.xaigd.split_labeled_train (seed 42, val_fraction 0.15) and load_labeled_test,
exactly as training and evaluation do. Nothing is deduplicated or removed. Writes JSON.

Usage: python scripts/verify_xaigd_split.py --dataset-local-dir DIR [--hf-cache-dir DIR] --out FILE
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.constants import ARTIFACT_LABELS  # noqa: E402
from src.datasets.xaigd import (  # noqa: E402
    _multilabel_targets,
    load_labeled_test,
    load_xaigd_labeled,
    split_labeled_train,
)

EXPECTED = {"labeled_train": 918, "train": 780, "val": 138, "test": 2419}
EXPECTED_VAL_POSITIVES = [91, 43, 7, 32, 67, 13, 9]


def _uids(raw):
    return [str(u).strip() for u in raw["uid"]]


def _digest(uids):
    return hashlib.sha256("\n".join(uids).encode()).hexdigest()


def _duplicates(uids):
    counts = Counter(uids)
    return {"images_with_shared_uid": sum(c for c in counts.values() if c > 1), "unique_uids": len(counts)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset-local-dir", required=True)
    ap.add_argument("--hf-cache-dir", default=None)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)

    full, _ = load_xaigd_labeled(local_dir=args.dataset_local_dir, cache_dir=args.hf_cache_dir)
    train_ds, val_ds, info = split_labeled_train(
        val_fraction=0.15, seed=42, local_dir=args.dataset_local_dir, cache_dir=args.hf_cache_dir
    )
    test_ds, _ = load_labeled_test(local_dir=args.dataset_local_dir, cache_dir=args.hf_cache_dir)

    tr, va, te = _uids(train_ds.ds), _uids(val_ds.ds), _uids(test_ds.ds)
    counts = {"labeled_train": len(full["labeled_train"]), "train": len(tr), "val": len(va), "test": len(te)}
    val_pos = _multilabel_targets(val_ds.ds).sum(axis=0).astype(int).tolist()
    report = {
        "split_function": "src.datasets.xaigd.split_labeled_train(val_fraction=0.15, seed=42)",
        "split_method": info["split_method"],
        "counts": counts,
        "expected_counts": EXPECTED,
        "counts_match": counts == EXPECTED,
        "category_order": ARTIFACT_LABELS,
        "train_positive_counts": info["train_positive_counts"],
        "val_positive_counts": val_pos,
        "expected_val_positive_counts": EXPECTED_VAL_POSITIVES,
        "val_positive_counts_match": val_pos == EXPECTED_VAL_POSITIVES,
        "test_positive_counts": _multilabel_targets(test_ds.ds).sum(axis=0).astype(int).tolist(),
        "uid_overlap": {
            "train_val": len(set(tr) & set(va)),
            "train_test": len(set(tr) & set(te)),
            "val_test": len(set(va) & set(te)),
        },
        "uid_duplicates": {"train": _duplicates(tr), "val": _duplicates(va), "test": _duplicates(te)},
        "uid_digests": {"train": _digest(tr), "val": _digest(va), "test": _digest(te)},
        "generators": {
            "val": dict(Counter(map(str, val_ds.ds["generator"]))),
            "test": dict(Counter(map(str, test_ds.ds["generator"]))),
        },
        "images_without_any_category": {
            "val": int((np.asarray(_multilabel_targets(val_ds.ds)).sum(axis=1) == 0).sum()),
            "test": int((np.asarray(_multilabel_targets(test_ds.ds)).sum(axis=1) == 0).sum()),
        },
    }
    Path(args.out).write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    ok = report["counts_match"] and report["val_positive_counts_match"] and report["uid_overlap"]["train_val"] == 0
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
