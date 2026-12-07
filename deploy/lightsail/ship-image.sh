#!/usr/bin/env bash
# Ship the locally verified TraceLens image + deploy files to a Lightsail instance and start it.
# Run from the project root on your Mac:
#   bash deploy/lightsail/ship-image.sh ubuntu@<STATIC_IP> ~/.ssh/<lightsail-key>.pem
# No registry: `docker save | ssh docker load` (≈590 MB gzip). The image is NOT rebuilt remotely,
# so production runs the exact bytes that passed scripts/verify_docker.sh.
set -euo pipefail

HOST=${1:?usage: ship-image.sh ubuntu@<ip> <ssh-key.pem>}
KEY=${2:?usage: ship-image.sh ubuntu@<ip> <ssh-key.pem>}
SSH=(ssh -i "$KEY" -o StrictHostKeyChecking=accept-new "$HOST")
cd "$(dirname "$0")/../.."
command -v docker >/dev/null || export PATH="/Applications/Docker.app/Contents/Resources/bin:$PATH"

if [ -n "$(git status --porcelain -- api_server.py src frontend Dockerfile requirements-docker*.txt)" ]; then
  echo "Uncommitted changes in image inputs; commit, rebuild and re-verify first." >&2
  exit 1
fi
TAG=$(git rev-parse --short=12 HEAD)
docker image inspect tracelens:local >/dev/null
docker tag tracelens:local "tracelens:$TAG"
echo "Shipping tracelens:$TAG to $HOST ..."
docker save "tracelens:$TAG" | gzip -1 | "${SSH[@]}" 'gunzip | docker load'

scp -i "$KEY" deploy/lightsail/compose.yaml deploy/lightsail/Caddyfile deploy/lightsail/env.example \
  "$HOST:/opt/tracelens/"
"${SSH[@]}" "TAG=$TAG bash -s" <<'REMOTE'
set -euo pipefail
cd /opt/tracelens
[ -f .env ] || cp env.example .env
sed -i "s/^TRACELENS_TAG=.*/TRACELENS_TAG=$TAG/" .env
if grep -q '^TRACELENS_SITE_ADDRESS=tracelens.example.com' .env; then
  echo "Image loaded. Now edit /opt/tracelens/.env (TRACELENS_SITE_ADDRESS = your domain), then run:"
  echo "  cd /opt/tracelens && docker compose up -d && docker compose ps"
  exit 0
fi
docker compose up -d
docker compose ps
REMOTE
