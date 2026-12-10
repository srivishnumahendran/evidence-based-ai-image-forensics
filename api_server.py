"""TraceLens entry point, kept for compatibility: ``uvicorn api_server:app``.

The implementation is in the ``server`` package (config, guards, inference, presentation,
readiness, routes). Model code and checkpoints are unchanged in ``src/`` and ``checkpoints/``.
"""

from server.app import app  # noqa: F401
from server.inference import analyze_sync, get_cv_pipeline, prepare_image  # noqa: F401
from server.presentation import build_visible_evidence_views, image_data_uri  # noqa: F401
