#!/usr/bin/env bash
set -euo pipefail

DRY_RUN=false
SSH_PORT="${SSH_PORT:-22}"

for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY_RUN=true ;;
    *)
      echo "Unknown argument: $arg" >&2
      exit 2
      ;;
  esac
done

run_cmd() {
  if [[ "$DRY_RUN" == "true" ]]; then
    printf '[DRY-RUN] %s\n' "$*"
  else
    "$@"
  fi
}

if [[ "$DRY_RUN" == "false" ]] && ! command -v ufw >/dev/null 2>&1; then
  echo "ufw command not found" >&2
  exit 1
fi

run_cmd ufw default deny incoming
run_cmd ufw default allow outgoing
run_cmd ufw allow "${SSH_PORT}/tcp" comment "SSH access"
run_cmd ufw allow 80/tcp comment "HTTP reverse proxy"
run_cmd ufw allow 443/tcp comment "HTTPS reverse proxy"
run_cmd ufw --force enable
run_cmd ufw status verbose
