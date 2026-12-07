#!/usr/bin/env bash
# Build, run and verify the TraceLens container end to end. Run from the project root:
#   bash scripts/verify_docker.sh
# Writes evidence to outputs/api/docker_verify_<timestamp>/ (git-ignored).
set -euo pipefail

cd "$(dirname "$0")/.."
BASE=http://127.0.0.1:8502
OUT="outputs/api/docker_verify_$(date +%Y%m%d_%H%M%S)"
SAMPLE=outputs/vlm/step78_live_crops/image_17_original.png
mkdir -p "$OUT"
log() { printf '\n=== %s\n' "$*" | tee -a "$OUT/summary.txt"; }
note() { echo "$*" | tee -a "$OUT/summary.txt"; }

wait_for() {  # wait_for <url> <timeout-seconds>; prints seconds taken or FAIL
  local url=$1 limit=$2 start=$SECONDS
  until curl -sf -o /dev/null "$url"; do
    (( SECONDS - start > limit )) && { echo "FAIL"; return 1; }
    sleep 0.5
  done
  echo $(( SECONDS - start ))
}

sample_memory() {  # sample_memory <file>: sample container memory every 0.5 s until killed
  while true; do
    docker stats --no-stream --format '{{.MemUsage}}' "$CID" >> "$1" 2>/dev/null || true
    sleep 0.5
  done
}

log "Environment"
docker version --format 'Docker client {{.Client.Version}}, server {{.Server.Version}} ({{.Server.Os}}/{{.Server.Arch}})' | tee -a "$OUT/summary.txt"
docker compose version | tee -a "$OUT/summary.txt"
if lsof -t -i :8502 -sTCP:LISTEN >/dev/null 2>&1 && ! docker compose ps -q tracelens | grep -q .; then
  note "Port 8502 is in use by a non-Docker process (native uvicorn?). Stop it first:"
  note "  kill \$(lsof -t -i :8502 -sTCP:LISTEN)"
  exit 1
fi

log "Build"
start=$SECONDS
docker compose build 2>&1 | tee "$OUT/build.log" | tail -5
note "build seconds: $(( SECONDS - start ))"
note "image size: $(docker image inspect tracelens:local --format '{{.Size}}' | awk '{printf "%.0f MB", $1/1e6}')"

log "Cold start (fresh container)"
docker compose down --remove-orphans >/dev/null 2>&1 || true
start=$SECONDS
docker compose up -d
CID=$(docker compose ps -q tracelens)
note "liveness  (/api/health 200) after: $(wait_for $BASE/api/health 300)s"
note "readiness at first probe: $(curl -s $BASE/api/ready)"
note "readiness (/api/ready 200)  after: $(wait_for $BASE/api/ready 300)s since 'up'"
note "/api/ready: $(curl -s $BASE/api/ready)"
for _ in $(seq 1 30); do
  status=$(docker inspect -f '{{.State.Health.Status}}' "$CID")
  [ "$status" = healthy ] && break
  sleep 2
done
note "docker health status: $status"
note "idle memory after warm-up: $(docker stats --no-stream --format '{{.MemUsage}}' "$CID")"

log "API + regression checks (with memory sampling during inference)"
sample_memory "$OUT/mem_samples.txt" & SAMPLER=$!
python3 tests/e2e/verify_api.py $BASE --out "$OUT/verify_api_first.json" | tee "$OUT/verify_api_first.txt" | tail -25 || API1=failed
kill $SAMPLER 2>/dev/null || true
note "peak sampled memory during inference: $(sed 's| /.*||' "$OUT/mem_samples.txt" | sort -h | tail -1) (limit $(head -1 "$OUT/mem_samples.txt" | sed 's|.*/ ||'))"
note "API checks (first run): ${API1:-passed}"

log "Browser journey against the container"
if command -v node >/dev/null && [ -d "/Applications/Google Chrome.app" ]; then
  npm --prefix tests/e2e ci --no-audit --no-fund >/dev/null
  node tests/e2e/dashboard_journey.mjs $BASE/ "$SAMPLE" "$OUT/browser" | tee "$OUT/browser.txt" | tail -4 || BROWSER=failed
  note "browser journey: ${BROWSER:-passed}"
else
  note "browser journey: NOT RUN (needs node + Google Chrome)"
fi

log "Restart and re-verify"
start=$SECONDS
docker compose restart tracelens
note "readiness after restart: $(wait_for $BASE/api/ready 300)s"
python3 tests/e2e/verify_api.py $BASE --out "$OUT/verify_api_after_restart.json" | tail -25 | tee "$OUT/verify_api_after_restart.txt" || API2=failed
note "API checks (after restart): ${API2:-passed}"
note "container restart count: $(docker inspect -f '{{.RestartCount}}' "$CID")"

docker compose logs --no-color tracelens > "$OUT/container.log" 2>&1
log "Done. Evidence in $OUT. Container left running at $BASE/ (stop: docker compose down)"
[ -z "${API1:-}${API2:-}${BROWSER:-}" ]
