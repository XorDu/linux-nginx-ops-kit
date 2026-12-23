#!/usr/bin/env bash
set -euo pipefail

JSON_MODE=false
TARGET_HOST="${1:-localhost}"
TARGET_PORT="${2:-80}"
TARGET_URL="${3:-}"

for arg in "$@"; do
  if [[ "$arg" == "--json" ]]; then
    JSON_MODE=true
  fi
done

if [[ "$TARGET_HOST" == "--json" ]]; then
  TARGET_HOST="localhost"
fi
if [[ "$TARGET_PORT" == "--json" ]]; then
  TARGET_PORT="80"
fi
if [[ "$TARGET_URL" == "--json" ]]; then
  TARGET_URL=""
fi

DNS_OK=false
if getent hosts "$TARGET_HOST" >/dev/null 2>&1; then
  DNS_OK=true
fi

TCP_OK=false
if command -v nc >/dev/null 2>&1; then
  if nc -z -w 2 "$TARGET_HOST" "$TARGET_PORT" >/dev/null 2>&1; then
    TCP_OK=true
  fi
elif command -v timeout >/dev/null 2>&1; then
  if timeout 2 bash -c "cat < /dev/null > /dev/tcp/${TARGET_HOST}/${TARGET_PORT}" >/dev/null 2>&1; then
    TCP_OK=true
  fi
fi

HTTP_STATUS="000"
HTTP_TIME="0"
if [[ -n "$TARGET_URL" ]] && command -v curl >/dev/null 2>&1; then
  HTTP_RESULT="$(curl -s -o /dev/null -w '%{http_code} %{time_total}' --max-time 5 "$TARGET_URL" || echo '000 0')"
  HTTP_STATUS="${HTTP_RESULT%% *}"
  HTTP_TIME="${HTTP_RESULT##* }"
fi

TLS_EXPIRY="none"
if [[ "$TARGET_PORT" == "443" ]] && command -v openssl >/dev/null 2>&1 && [[ "$TCP_OK" == "true" ]]; then
  TLS_EXPIRY="$(echo | openssl s_client -servername "$TARGET_HOST" -connect "${TARGET_HOST}:${TARGET_PORT}" 2>/dev/null | openssl x509 -noout -enddate 2>/dev/null | cut -d= -f2 || echo 'none')"
fi

if [[ "$JSON_MODE" == "true" ]]; then
  printf '{"host":"%s","port":%s,"dns_ok":%s,"tcp_ok":%s,"http_status":"%s","http_time_s":"%s","tls_expiry":"%s"}\n' \
    "$TARGET_HOST" "$TARGET_PORT" "$DNS_OK" "$TCP_OK" "$HTTP_STATUS" "$HTTP_TIME" "$TLS_EXPIRY"
else
  echo "host=${TARGET_HOST} port=${TARGET_PORT} dns_ok=${DNS_OK} tcp_ok=${TCP_OK} http_status=${HTTP_STATUS} http_time_s=${HTTP_TIME} tls_expiry=${TLS_EXPIRY}"
fi
