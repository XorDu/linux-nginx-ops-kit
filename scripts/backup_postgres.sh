#!/usr/bin/env bash
set -euo pipefail

DRY_RUN=false
BACKUP_DIR="${BACKUP_DIR:-/var/backups/postgres}"
RETENTION_DAYS="${RETENTION_DAYS:-7}"
PG_DSN="${PG_DSN:-postgresql://localhost:5432/postgres}"

for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY_RUN=true ;;
    *)
      echo "Unknown argument: $arg" >&2
      exit 2
      ;;
  esac
done

TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"
ARCHIVE_PATH="${BACKUP_DIR}/pg_backup_${TIMESTAMP}.dump"
MANIFEST_PATH="${ARCHIVE_PATH}.sha256"

if [[ "$DRY_RUN" == "true" ]]; then
  echo "[DRY-RUN] mkdir -p ${BACKUP_DIR}"
  echo "[DRY-RUN] pg_dump --format=custom --file=${ARCHIVE_PATH} ${PG_DSN}"
  echo "[DRY-RUN] sha256sum ${ARCHIVE_PATH} > ${MANIFEST_PATH}"
  echo "[DRY-RUN] sha256sum -c ${MANIFEST_PATH}"
  echo "[DRY-RUN] find ${BACKUP_DIR} -type f -name 'pg_backup_*.dump' -mtime +${RETENTION_DAYS} -delete"
  exit 0
fi

mkdir -p "$BACKUP_DIR"
pg_dump --format=custom --file="$ARCHIVE_PATH" "$PG_DSN"

(
  cd "$BACKUP_DIR"
  sha256sum "$(basename "$ARCHIVE_PATH")" > "$(basename "$MANIFEST_PATH")"
  sha256sum -c "$(basename "$MANIFEST_PATH")"
)

find "$BACKUP_DIR" -type f -name 'pg_backup_*.dump' -mtime +"$RETENTION_DAYS" -delete
find "$BACKUP_DIR" -type f -name 'pg_backup_*.dump.sha256' -mtime +"$RETENTION_DAYS" -delete
echo "Backup verified: ${ARCHIVE_PATH}"
