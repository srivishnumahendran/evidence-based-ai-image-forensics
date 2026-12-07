#!/usr/bin/env bash
# Build, run and verify the TraceLens container end to end. Run from the project root:
#   bash scripts/verify_docker.sh
# Writes evidence to outputs/api/docker_verify_<timestamp>/ (git-ignored).
# Touches only the Compose project "tracelens"; other containers/volumes are left alone.
set -euo pipefail

cd "$(dirname "$0")/.."
# Docker Desktop installs its CLI inside the app bundle; it may not be on PATH yet.
command -v docker >/dev/null || export PATH="/Applications/Docker.app/Contents/Resources/bin:$PATH"
BASE=http://127.0.0.1:8502
OUT="outputs/api/docker_verify_$(date +%Y%m%d_%H%M%S)"
SAMPLE=outputs/vlm/step78_live_crops/image_17_original.png
mkdir -p "$OUT"
log() { printf '\n=== %s\n' "$*" | tee -a "$OUT/summary.txt"; }
note() { echo "$*" | tee -a "$OUT/summary.txt"; }

wait_for() {  # wait_for <url> <timeout-seconds>; prints seconds (0.1 s resolution) or FAIL
  local url=$1 limit=$2 start
  start=$(python3 -c 'import time; print(time.time())')
  until curl -sf -o /dev/null "$url"; do
    python3 -c "import time,sys; sys.exit(0 if time.time()-$start < $limit else 1)" || { echo "FAIL"; return 1; }
    sleep 0.2
  done
  python3 -c "import time; print(round(time.time()-$start, 1))"
}

sample_memory() {  # sample_memory <file>: "<epoch> <MemUsage>" per line, back to back until killed
  while true; do
    printf '%s %s\n' "$(python3 -c 'import time; print(round(time.time(),2))')" \
      "$(docker stats --no-stream --format '{{.MemUsage}}' "$CID" 2>/dev/null)" >> "$1"
  done
}

memory_report() {  # memory_report <file>: peak/min/median of samples + measured interval
  python3 - "$1" <<'PY'
import re, statistics, sys
units = {"B": 1 / 2**20, "KiB": 1 / 1024, "MiB": 1, "GiB": 1024}
rows = []
for line in open(sys.argv[1]):
    m = re.match(r"([\d.]+) ([\d.]+)(B|KiB|MiB|GiB) / ([\d.]+)(B|KiB|MiB|GiB)", line.strip())
    if m:
        rows.append((float(m[1]), float(m[2]) * units[m[3]], float(m[4]) * units[m[5]]))
if len(rows) < 2:
    print("too few samples"); sys.exit()
gaps = [b[0] - a[0] for a, b in zip(rows, rows[1:])]
mem = [r[1] for r in rows]
print(f"{len(rows)} samples over {rows[-1][0]-rows[0][0]:.1f}s; measured interval median {statistics.median(gaps):.2f}s "
      f"(min {min(gaps):.2f}s, max {max(gaps):.2f}s); memory min {min(mem):.0f} MiB, median {statistics.median(mem):.0f} MiB, "
      f"highest sample {max(mem):.0f} MiB (limit {rows[0][2]:.0f} MiB). Highest SAMPLE, not a guaranteed peak.")
PY
}

serving_process() {
  note "listener on :8502: $(lsof -nP -i :8502 -sTCP:LISTEN 2>/dev/null | awk 'NR>1 {print $1" pid="$2}' | sort -u | tr '\n' ' ')"
}

log "Environment"
docker version --format 'Docker client {{.Client.Version}}, server {{.Server.Version}} ({{.Server.Os}}/{{.Server.Arch}})' | tee -a "$OUT/summary.txt"
docker compose version | tee -a "$OUT/summary.txt"
docker info --format 'Docker VM: {{.NCPU}} CPUs, {{.MemTotal}} bytes memory' | tee -a "$OUT/summary.txt"
if lsof -t -i :8502 -sTCP:LISTEN >/dev/null 2>&1 && ! docker compose ps -q tracelens | grep -q .; then
  note "Port 8502 is in use by a non-Docker process (native uvicorn?). Stop it first:"
  note "  kill \$(lsof -t -i :8502 -sTCP:LISTEN)"
  exit 1
fi

log "Build"
# Image inputs must be committed so the image can be traced to one commit (label + release tag).
IMAGE_INPUTS=(api_server.py server src frontend Dockerfile .dockerignore requirements-docker.txt requirements-docker.lock.txt)
export TRACELENS_REVISION; TRACELENS_REVISION=$(git rev-parse HEAD)
if [ -n "$(git status --porcelain -- "${IMAGE_INPUTS[@]}")" ]; then
  TRACELENS_REVISION="$TRACELENS_REVISION-dirty"
  note "WARNING: uncommitted image inputs; image labelled $TRACELENS_REVISION and NOT releasable"
fi
note "source revision: $TRACELENS_REVISION"
start=$SECONDS
docker compose build 2>&1 | tee "$OUT/build.log" | tail -5
note "build seconds: $(( SECONDS - start ))"
note "image size: $(docker image inspect tracelens:local --format '{{.Size}}' | awk '{printf "%.0f MB (%.2f GiB)", $1/1e6, $1/2^30}')"
note "image ID: $(docker image inspect tracelens:local --format '{{.Id}}')"
note "image revision label: $(docker image inspect tracelens:local --format '{{index .Config.Labels "org.opencontainers.image.revision"}}')"
docker history --format '{{.Size}}\t{{.CreatedBy}}' tracelens:local | cut -c1-140 > "$OUT/image_layers.txt"

log "True cold start (warm-up disabled): first request pays model load"
docker compose down --remove-orphans >/dev/null 2>&1 || true
TRACELENS_WARMUP=0 docker compose up -d
CID=$(docker compose ps -q tracelens)
note "liveness after: $(wait_for $BASE/api/health 300)s"
note "readiness before any request: $(curl -s -w ' HTTP %{http_code}' $BASE/api/ready)"
for i in 1 2 3; do
  note "cold-start run, request $i: $(curl -s -o /dev/null -w '%{http_code} %{time_total}s' -F "file=@$SAMPLE;type=image/png" -F include_vlm=false $BASE/api/analyze)"
done
note "readiness after first request: $(curl -s -w ' HTTP %{http_code}' $BASE/api/ready)"

log "Normal start (warm-up enabled, as configured in compose.yaml)"
docker compose down >/dev/null
docker compose up -d
CID=$(docker compose ps -q tracelens)
note "container: $CID ($(docker inspect -f '{{.Name}} image={{.Config.Image}}' "$CID"))"
serving_process
note "liveness  (/api/health 200) after: $(wait_for $BASE/api/health 300)s"
note "readiness at first probe: $(curl -s $BASE/api/ready)"
note "readiness (/api/ready 200)  after: $(wait_for $BASE/api/ready 300)s since liveness"
note "/api/ready: $(curl -s $BASE/api/ready)"
for _ in $(seq 1 40); do
  status=$(docker inspect -f '{{.State.Health.Status}}' "$CID")
  [ "$status" = healthy ] && break
  sleep 2
done
note "docker health status: $status"
note "idle memory after warm-up: $(docker stats --no-stream --format '{{.MemUsage}}' "$CID")"

log "API + regression checks (memory sampled during inference)"
sample_memory "$OUT/mem_samples.txt" & SAMPLER=$!
python3 tests/e2e/verify_api.py $BASE --out "$OUT/verify_api_first.json" > "$OUT/verify_api_first.txt" || API1=failed
kill $SAMPLER 2>/dev/null || true; wait $SAMPLER 2>/dev/null || true
tail -32 "$OUT/verify_api_first.txt"
note "memory during API checks: $(memory_report "$OUT/mem_samples.txt")"
note "API checks (first run): ${API1:-passed}"

log "Inside the container: CPU-only import hygiene and installed packages"
docker compose exec -T tracelens python - <<'PY' | tee -a "$OUT/summary.txt" || IMPORTS=failed
import sys, importlib.util, api_server, torch
optional = ("datasets", "pyarrow", "sklearn", "clearml", "transformers", "qwen_vl_utils", "bitsandbytes", "accelerate")
loaded = [m for m in optional if m in sys.modules]
installed = [m for m in optional if importlib.util.find_spec(m)]
print(f"torch {torch.__version__}, CUDA build: {torch.version.cuda}, cuda available: {torch.cuda.is_available()}")
print(f"optional packages imported: {loaded or 'none'}; installed: {installed or 'none'}")
sys.exit(1 if loaded or installed or torch.version.cuda else 0)
PY
note "import hygiene: ${IMPORTS:-passed}"

log "Browser journey against the container"
serving_process
before=$(docker compose logs --no-color tracelens 2>/dev/null | grep -c 'POST /api/analyze' || true)
if command -v node >/dev/null && [ -d "/Applications/Google Chrome.app" ]; then
  npm --prefix tests/e2e ci --no-audit --no-fund >/dev/null
  node tests/e2e/dashboard_journey.mjs $BASE/ "$SAMPLE" "$OUT/browser" > "$OUT/browser.txt" || BROWSER=failed
  tail -4 "$OUT/browser.txt"
  after=$(docker compose logs --no-color tracelens 2>/dev/null | grep -c 'POST /api/analyze' || true)
  note "container log POST /api/analyze lines during journey: $(( after - before ))"
  note "browser journey: ${BROWSER:-passed}"
  node tests/e2e/request_behaviour.mjs $BASE/ "$SAMPLE" outputs/vlm/step78_live_crops/image_0_original.png "$OUT/request_behaviour" > "$OUT/request_behaviour.txt" || REQUESTS=failed
  tail -2 "$OUT/request_behaviour.txt"
  note "request behaviour (stale responses, stop waiting, timeout, 429, network): ${REQUESTS:-passed}"
else
  note "browser journey: NOT RUN (needs node + Google Chrome)"
fi

log "Restart and re-verify"
docker compose restart tracelens
note "liveness after restart: $(wait_for $BASE/api/health 300)s"
note "readiness after restart: $(wait_for $BASE/api/ready 300)s after liveness"
python3 tests/e2e/verify_api.py $BASE --out "$OUT/verify_api_after_restart.json" > "$OUT/verify_api_after_restart.txt" || API2=failed
tail -32 "$OUT/verify_api_after_restart.txt"
note "API checks (after restart): ${API2:-passed}"
note "container started at: $(docker inspect -f '{{.State.StartedAt}}' "$CID") (same container id $CID)"

docker compose logs --no-color tracelens > "$OUT/container.log" 2>&1

if [ -z "${API1:-}${API2:-}${BROWSER:-}${REQUESTS:-}${IMPORTS:-}" ] && [[ "$TRACELENS_REVISION" != *-dirty ]]; then
  log "Release archive (exactly what ship-image.sh deploys)"
  TAG=$(git rev-parse --short=12 HEAD)
  REL=outputs/api/release; mkdir -p "$REL"
  docker tag tracelens:local "tracelens:$TAG"
  docker save "tracelens:$TAG" | gzip -n -1 > "$REL/tracelens-$TAG.tar.gz"
  (cd "$REL" && shasum -a 256 "tracelens-$TAG.tar.gz" > "tracelens-$TAG.tar.gz.sha256")
  printf '{"tag": "%s", "revision": "%s", "image_id": "%s", "archive": "%s", "archive_sha256": "%s", "archive_bytes": %s, "verify_evidence": "%s"}\n' \
    "$TAG" "$TRACELENS_REVISION" "$(docker image inspect tracelens:local --format '{{.Id}}')" "$REL/tracelens-$TAG.tar.gz" \
    "$(cut -d' ' -f1 "$REL/tracelens-$TAG.tar.gz.sha256")" "$(stat -f %z "$REL/tracelens-$TAG.tar.gz")" "$OUT" > "$REL/tracelens-$TAG.json"
  tee -a "$OUT/summary.txt" < "$REL/tracelens-$TAG.json"
else
  note "No release archive: a check failed or the image inputs were uncommitted."
fi
log "Done. Evidence in $OUT. Container left running at $BASE/ (stop: docker compose down)"
[ -z "${API1:-}${API2:-}${BROWSER:-}${REQUESTS:-}${IMPORTS:-}" ]
