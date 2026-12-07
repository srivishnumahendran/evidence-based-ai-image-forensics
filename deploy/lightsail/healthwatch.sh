#!/usr/bin/env bash
# TraceLens host watchdog, run every 5 minutes by /etc/cron.d/tracelens-healthwatch.
# Logs one line per run to the journal:  journalctl -t tracelens-healthwatch --since today
#  - public HTTPS readiness with FULL certificate verification (system trust store),
#    connecting to 127.0.0.1 while validating the certificate for the public IP/name;
#  - certificate expiry (Caddy renews ~2 days before expiry; < 1 day left means renewal is failing);
#  - Docker health: restart the app if unhealthy (restart: unless-stopped only covers crashes);
#  - disk usage.
set -uo pipefail
cd /opt/tracelens || exit 1
SITE=$(grep -E '^TRACELENS_SITE_ADDRESS=' .env | cut -d= -f2-)
say() { logger -t tracelens-healthwatch -- "$*"; }

status=OK
ready=$(curl -sS --max-time 15 --connect-to "$SITE:443:127.0.0.1:443" -o /dev/null -w '%{http_code}' "https://$SITE/api/ready" 2>&1) || status=FAIL
[ "$ready" = 200 ] || status=FAIL

cert_end=$(echo | timeout 10 openssl s_client -connect 127.0.0.1:443 -noservername 2>/dev/null | openssl x509 -noout -enddate 2>/dev/null | cut -d= -f2)
cert_left_h=unknown
if [ -n "$cert_end" ]; then
  cert_left_h=$(( ( $(date -d "$cert_end" +%s) - $(date +%s) ) / 3600 ))
  [ "$cert_left_h" -lt 24 ] && status=FAIL && say "WARNING certificate expires in ${cert_left_h}h (renewal failing?): docker compose logs caddy"
fi

health=$(docker inspect -f '{{.State.Health.Status}}' "$(docker compose ps -q tracelens)" 2>/dev/null || echo missing)
if [ "$health" = unhealthy ]; then
  say "app unhealthy: restarting tracelens container"
  docker compose restart tracelens >/dev/null 2>&1
  status=RESTARTED
fi

disk=$(df --output=pcent / | tail -1 | tr -dc '0-9')
[ "$disk" -ge 85 ] && say "WARNING disk ${disk}% used: docker image prune -a --filter until=168h"

say "$status ready=$ready cert_hours_left=$cert_left_h app_health=$health disk=${disk}% mem_avail_mb=$(free -m | awk '/Mem:/ {print $7}') load=$(cut -d' ' -f1-3 /proc/loadavg)"
