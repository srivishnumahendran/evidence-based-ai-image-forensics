# syntax=docker/dockerfile:1
# TraceLens: React frontend + FastAPI CPU inference in one Linux image.
#   docker compose up --build        (see README.md)
# Stage 1 builds frontend/dist; stage 2 builds a Python venv; stage 3 is the runtime.

############################ 1. Frontend build ############################
FROM node:24.20.0-bookworm-slim AS frontend
WORKDIR /build/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

######################## 2. Python dependencies ###########################
FROM python:3.12.16-slim-bookworm AS python-deps
ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1
RUN python -m venv /opt/venv
ENV PATH=/opt/venv/bin:$PATH
COPY requirements-docker.txt requirements-docker.lock.txt /tmp/
# Direct pins from requirements-docker.txt, every transitive version fixed by the lock.
RUN pip install -r /tmp/requirements-docker.txt -c /tmp/requirements-docker.lock.txt \
 && pip check

############################### 3. Runtime ################################
FROM python:3.12.16-slim-bookworm AS runtime
ENV PATH=/opt/venv/bin:$PATH \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TRACELENS_ENABLE_VLM=0 \
    TRACELENS_WARMUP=1 \
    HF_HUB_OFFLINE=1 \
    TRANSFORMERS_OFFLINE=1

RUN useradd --create-home --uid 10001 tracelens
WORKDIR /app

COPY --from=python-deps /opt/venv /opt/venv
# Application code (server/ = web service, src/ = research models) and only the two checkpoints the API loads (sizes/hashes in docs/EVIDENCE.md).
COPY api_server.py ./
COPY server/ ./server/
COPY src/ ./src/
COPY checkpoints/deit_tiny_detector.pt checkpoints/deit_region_calibrated.pt ./checkpoints/
COPY --from=frontend /build/frontend/dist ./frontend/dist

USER tracelens
EXPOSE 8502

# Provenance (last, so it never invalidates cached layers): the git commit the image was built
# from. scripts/verify_docker.sh passes it; deploy/lightsail/ship-image.sh refuses a mismatch.
ARG TRACELENS_REVISION=unknown
LABEL org.opencontainers.image.title="TraceLens" \
      org.opencontainers.image.source="https://github.com/srivishnumahendran/evidence-based-ai-image-forensics" \
      org.opencontainers.image.revision="${TRACELENS_REVISION}"

# Healthy = models loaded AND a warm-up inference succeeded (not merely "process up").
HEALTHCHECK --interval=15s --timeout=6s --start-period=120s --retries=3 \
  CMD ["python", "-c", "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8502/api/ready', timeout=5).status == 200 else 1)"]

# One worker: each worker loads its own copy of both models (~0.45 GiB idle in the container).
# Connection cap + short keep-alive bound slow or abusive clients (analysis itself is capped
# in-app by TRACELENS_MAX_PENDING_ANALYSES).
CMD ["uvicorn", "api_server:app", "--host", "0.0.0.0", "--port", "8502", "--workers", "1", \
     "--limit-concurrency", "32", "--timeout-keep-alive", "5"]
