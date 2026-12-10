STAGE 92+93 — guarded backend evidence review and Qwen structured observation

No CV checkpoint, model weight, training configuration, thresholds or frontend changes.
Existing Stage 1 / Stage 2 numeric outputs are regression-tested on saved image17.
Qwen receives original image plus unaltered crop and is allowed to abstain.
Every VLM description and spatial region remains UNVERIFIED pending human review.

INSTALL from SageMaker project root after uploading ZIP to home directory:

cd ~/ai_image_forensics_improved
unzip -o ~/forensics_stage92_93_fast_bundle.zip -d .
python scripts/apply_fast_improvements.py
python -m py_compile api_server.py src/inference/evidence_quality.py src/vlm/structured_observer.py
npm --prefix frontend run build
PYTHONPATH="$PWD" python -m pytest -q tests/test_improvement_protocol.py
PYTHONPATH="$PWD" python scripts/restart_and_test_fast_improvements.py --with-vlm

If Qwen fails, independent Stage 1+2 results remain available; see outputs/api/server.log.
No GPU training or dataset download is required.

RESTORE (if necessary): stop port 8502 server; copy latest
report_archive/api_backups/api_server.before_step92_93_*.py to api_server.py;
restart the existing server. Original model checkpoints untouched.
