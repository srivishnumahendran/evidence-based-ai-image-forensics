#!/usr/bin/env bash
# Ship the verified TraceLens release to the Lightsail instance and start it. From the project root:
#   bash scripts/verify_docker.sh                         # builds, verifies, writes outputs/api/release/
#   bash deploy/lightsail/ship-image.sh <STATIC_IP> [ssh-private-key]
# No registry: the gzip'd `docker save` archive produced by verify_docker.sh is copied over SSH,
# its SHA-256 is checked on both ends, and the loaded image ID must equal the verified one. The
# image is never rebuilt remotely, so production runs the exact bytes that passed the checks.
set -euo pipefail

IP=${1:?usage: ship-image.sh <static-ip> [ssh-key]}
KEY=${2:-$HOME/.ssh/tracelens-lightsail}
HOST=ubuntu@$IP
SSH=(ssh -i "$KEY" -o StrictHostKeyChecking=accept-new -o ConnectTimeout=15 "$HOST")
cd "$(dirname "$0")/../.."
command -v docker >/dev/null || export PATH="/Applications/Docker.app/Contents/Resources/bin:$PATH"

IMAGE_INPUTS=(api_server.py server src frontend Dockerfile .dockerignore requirements-docker.txt requirements-docker.lock.txt)
if [ -n "$(git status --porcelain -- "${IMAGE_INPUTS[@]}")" ]; then
  echo "Uncommitted changes in image inputs; commit, then run scripts/verify_docker.sh again." >&2
  exit 1
fi
TAG=$(git rev-parse --short=12 HEAD)
REL=outputs/api/release
ARCHIVE=$REL/tracelens-$TAG.tar.gz
[ -f "$ARCHIVE" ] && [ -f "$REL/tracelens-$TAG.json" ] || {
  echo "No verified release for $TAG. Run scripts/verify_docker.sh at this commit first." >&2; exit 1; }
(cd "$REL" && shasum -a 256 -c "tracelens-$TAG.tar.gz.sha256" >/dev/null) || { echo "Local archive checksum mismatch" >&2; exit 1; }
SHA=$(cut -d' ' -f1 "$REL/tracelens-$TAG.tar.gz.sha256")
IMAGE_ID=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['image_id'])" "$REL/tracelens-$TAG.json")
LABEL=$(docker image inspect "tracelens:$TAG" --format '{{index .Config.Labels "org.opencontainers.image.revision"}}' 2>/dev/null || true)
[ "$LABEL" = "$(git rev-parse HEAD)" ] || { echo "Image revision label '$LABEL' does not match HEAD" >&2; exit 1; }
echo "Release tracelens:$TAG  image $IMAGE_ID  archive sha256 $SHA"

if "${SSH[@]}" "docker image inspect tracelens:$TAG --format '{{.Id}}'" 2>/dev/null | grep -qx "$IMAGE_ID"; then
  echo "Image already loaded on the instance with the same ID; skipping transfer."
else
  scp -q -i "$KEY" "$ARCHIVE" "$HOST:/tmp/tracelens-$TAG.tar.gz"
  "${SSH[@]}" "echo '$SHA  /tmp/tracelens-$TAG.tar.gz' | sha256sum -c --quiet && gunzip -c /tmp/tracelens-$TAG.tar.gz | docker load && rm /tmp/tracelens-$TAG.tar.gz"
fi
REMOTE_ID=$("${SSH[@]}" "docker image inspect tracelens:$TAG --format '{{.Id}}'")
[ "$REMOTE_ID" = "$IMAGE_ID" ] || { echo "Image ID mismatch after load: $REMOTE_ID" >&2; exit 1; }
echo "Remote image ID matches the verified image: $REMOTE_ID"

scp -q -i "$KEY" deploy/lightsail/compose.yaml deploy/lightsail/Caddyfile deploy/lightsail/env.example \
  deploy/lightsail/healthwatch.sh "$HOST:/opt/tracelens/"
"${SSH[@]}" "TAG=$TAG IP=$IP bash -s" <<'REMOTE'
set -euo pipefail
cd /opt/tracelens
[ -f .env ] || cp env.example .env
PREVIOUS=$(grep -E '^TRACELENS_TAG=' .env | cut -d= -f2- || true)
sed -i "s/^TRACELENS_TAG=.*/TRACELENS_TAG=$TAG/" .env
sed -i "s/^TRACELENS_SITE_ADDRESS=REPLACE_WITH_STATIC_IP$/TRACELENS_SITE_ADDRESS=$IP/" .env
chmod 600 .env; chmod 755 healthwatch.sh
echo "*/5 * * * * ubuntu /opt/tracelens/healthwatch.sh" | sudo tee /etc/cron.d/tracelens-healthwatch >/dev/null
echo "previous release: ${PREVIOUS:-none} -> new release: $TAG" | tee -a releases.log
docker compose up -d
docker compose ps
REMOTE
