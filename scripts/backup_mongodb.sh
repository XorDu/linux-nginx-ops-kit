#!/usr/bin/env bash
set -euo pipefail

DRY_RUN=false
BACKUP_DIR="${BACKUP_DIR:-/var/backups/mongodb}"
RETENTION_DAYS="${RETENTION_DAYS:-7}"
MONGODB_URI="${MONGODB_URI:-mongodb://localhost:27017}"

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
ARCHIVE_PATH="${BACKUP_DIR}/mongo_backup_${TIMESTAMP}.archive.gz"
MANIFEST_PATH="${ARCHIVE_PATH}.sha256"

if [[ "$DRY_RUN" == "true" ]]; then
  echo "[DRY-RUN] mkdir -p ${BACKUP_DIR}"
  echo "[DRY-RUN] mongodump --uri=${MONGODB_URI} --archive=${ARCHIVE_PATH} --gzip"
  echo "[DRY-RUN] sha256sum ${ARCHIVE_PATH} > ${MANIFEST_PATH}"
  echo "[DRY-RUN] sha256sum -c ${MANIFEST_PATH}"
  echo "[DRY-RUN] find ${BACKUP_DIR} -type f -name 'mongo_backup_*.archive.gz' -mtime +${RETENTION_DAYS} -delete"
  exit 0
fi

mkdir -p "$BACKUP_DIR"
mongodump --uri="$MONGODB_URI" --archive="$ARCHIVE_PATH" --gzip

(
  cd "$BACKUP_DIR"
  sha256sum "$(basename "$ARCHIVE_PATH")" > "$(basename "$MANIFEST_PATH")"
  sha256sum -c "$(basename "$MANIFEST_PATH")"
)

find "$BACKUP_DIR" -type f -name 'mongo_backup_*.archive.gz' -mtime +"$RETENTION_DAYS" -delete
find "$BACKUP_DIR" -type f -name 'mongo_backup_*.archive.gz.sha256' -mtime +"$RETENTION_DAYS" -delete
echo "Backup verified: ${ARCHIVE_PATH}"
