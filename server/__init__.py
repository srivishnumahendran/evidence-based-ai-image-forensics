"""TraceLens web service: FastAPI routes, request guards and response formatting.

The research code (models, training, evaluation) lives in ``src/``; this package only wires
the saved checkpoints into an HTTP API and serves the compiled React frontend.
Entry point: ``uvicorn api_server:app`` (``api_server.py`` re-exports ``server.app.app``).
"""
