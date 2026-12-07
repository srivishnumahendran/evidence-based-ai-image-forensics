Stage 93B: Plain-language Qwen prompt and fail-closed output handling
=================================================================
Purpose: previous JSON-style prompt generated malformed text. The replacement
uses a simpler image description task and formats the output deterministically.

Copy ZIP to project or ~/ directory and run from project:
  unzip -o "$HOME/forensics_stage93b_qwen_repair.zip" -d .
  bash scripts/run_qwen_v2_fast.sh

If ZIP is in project directory, use its path instead of $HOME.

No checkpoints, CV predictions or thresholds are changed. Previous observer
backup saved under report_archive/api_backups/. This is still an experimental
visual model: a clean and legible output is NOT proof that the description is
correct. If model output is malformed, the app states that no dependable
visual description could be produced rather than printing the garbage.
