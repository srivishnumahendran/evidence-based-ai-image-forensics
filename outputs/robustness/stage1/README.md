# Stage 1 robustness matrix (run 2026-12-09)

Protocol: [docs/ROBUSTNESS_PROTOCOL.md](../../../docs/ROBUSTNESS_PROTOCOL.md) (commit `f46ec6b`), fixed before any perturbed inference. Code at `9a982c3`. All 15 conditions completed on the first attempt, each on the same 7,000 hash-verified Tiny-GenImage validation images. The detector `checkpoints/deit_tiny_detector.pt` (SHA-256 `40a30bf1…8127`) and the threshold 0.5141081809997559 were unchanged. CPU only, torch 2.2.2. Total compute 2,218 s (05:04–05:41 UTC).

- [summary.md](summary.md): readable tables (AUROC for each subset, fixed-threshold metrics, real-image false-positive rate, per-generator detection, all changes vs `clean`).
- [summary.csv](summary.csv): the same data, machine-readable. Undefined values would be empty; none occurred.
- [validation.json](validation.json): counts and consistency checks for each condition, plus the clean-vs-baseline cross-check.
- [run_log.jsonl](run_log.jsonl): per-condition command, start and end times, exit code.
- `<condition_id>/deit_tiny/`: evaluator outputs. The local checkpoint and data paths were shortened after the run; no metric was edited.

Regenerate the summary without inference: `python scripts/summarize_robustness.py`.

Interpretation and limits: [docs/REPORT_RESULTS.md](../../../docs/REPORT_RESULTS.md), section "Stage 1 robustness (sensitivity) evaluation".
