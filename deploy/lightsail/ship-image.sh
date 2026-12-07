#!/usr/bin/env bash
# Ship the locally verified TraceLens image + deploy files to the Lightsail instance and start it.
# Run from the project root on your Mac:
#   bash deploy/lightsail/ship-image.sh <STATIC_IP> [ssh-private-key]
# No registry: `docker save | ssh docker load` (~590 MB gzip). The image is NOT rebuilt remotely,
# so production runs the exact bytes that passed scripts/verify_docker.sh.
set -euo pipefail

IP=${1:?usage: ship-image.sh <static-ip> [ssh-key]}
KEY=${2:-$HOME/.ssh/tracelens-lightsail}
HOST=ubuntu@$IP
SSH=(ssh -i "$KEY" -o StrictHostKeyChecking=accept-new -o ConnectTimeout=15 "$HOST")
cd "$(dirname "$0")/../.."
command -v docker >/dev/null || export PATH="/Applications/Docker.app/Contents/Resources/bin:$PATH"

if [ -n "$(git status --porcelain -- api_server.py src frontend Dockerfile requirements-docker*.txt)" ]; then
  echo "Uncommitted changes in image inputs; commit, rebuild and re-verify first." >&2
  exit 1
fi
TAG=$(git rev-parse --short=12 HEAD)
IMAGE_ID=$(docker image inspect tracelens:local --format '{{.Id}}')
docker tag tracelens:local "tracelens:$TAG"
echo "Shipping tracelens:$TAG (image $IMAGE_ID) to $HOST ..."
if "${SSH[@]}" "docker image inspect tracelens:$TAG --format '{{.Id}}'" 2>/dev/null | grep -qx "$IMAGE_ID"; then
  echo "Image already present on the instance with the same ID; skipping transfer."
else
  docker save "tracelens:$TAG" | gzip -1 | "${SSH[@]}" 'gunzip | docker load'
fi
REMOTE_ID=$("${SSH[@]}" "docker image inspect tracelens:$TAG --format '{{.Id}}'")
[ "$REMOTE_ID" = "$IMAGE_ID" ] || { echo "Image ID mismatch after load: $REMOTE_ID" >&2; exit 1; }
echo "Remote image ID matches: $REMOTE_ID"

scp -q -i "$KEY" deploy/lightsail/compose.yaml deploy/lightsail/Caddyfile deploy/lightsail/env.example \
  deploy/lightsail/healthwatch.sh "$HOST:/opt/tracelens/"
"${SSH[@]}" "TAG=$TAG IP=$IP bash -s" <<'REMOTE'
set -euo pipefail
cd /opt/tracelens
[ -f .env ] || cp env.example .env
sed -i "s/^TRACELENS_TAG=.*/TRACELENS_TAG=$TAG/" .env
sed -i "s/^TRACELENS_SITE_ADDRESS=REPLACE_WITH_STATIC_IP$/TRACELENS_SITE_ADDRESS=$IP/" .env
chmod 600 .env; chmod 755 healthwatch.sh
echo "*/5 * * * * ubuntu /opt/tracelens/healthwatch.sh" | sudo tee /etc/cron.d/tracelens-healthwatch >/dev/null
docker compose up -d
docker compose ps
REMOTE
