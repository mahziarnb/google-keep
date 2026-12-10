#!/usr/bin/env bash
# Encrypted backup of the database and the user files (P9-T01, ADR-009).
#
# Usage (from anywhere, in bash / Git Bash):  scripts/backup.sh
#
# Steps (ADR-009):
#   1. stop worker and api (Caddy answers /api with 503 "maintenance")
#   2. pg_dump --format=custom of the application database
#   3. tar of the STORAGE_HOST_PATH folder
#   4. start api and worker again and wait until they are healthy
#   5. put both in one bundle and encrypt it with gpg --symmetric (AES256)
#   6. keep only the newest BACKUP_KEEP_DAILY bundles in BACKUP_DIR
#
# Settings come from the environment, then from the env file, then defaults:
#   ENV_FILE                env file of the stack       (default: .env)
#   COMPOSE_FILES           compose files, space separated
#                           (default: "compose.yaml compose.prod.yaml")
#   COMPOSE_PROJECT_NAME    compose project name        (default: compose's own)
#   STORAGE_HOST_PATH       user files folder           (default: ./data/storage)
#   BACKUP_DIR              where bundles are written   (default: ./backups)
#   BACKUP_KEEP_DAILY       bundles to keep             (default: 7)
#   BACKUP_PASSPHRASE_FILE  file holding the gpg passphrase (required; keep it
#                           outside the repository with mode 600)
# Relative paths are relative to the repository root, like in compose.yaml.
#
# Needs: docker compose, tar and gpg on the host. Copy each bundle off the
# server too (see the deployment runbook).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

step() { printf '\n==> %s\n' "$1"; }
die() { printf 'backup: %s\n' "$1" >&2; exit 1; }

ENV_FILE="${ENV_FILE:-.env}"
[ -f "$ENV_FILE" ] || die "env file not found: $ENV_FILE"

# Value of KEY: the environment wins, then the env file, then the default.
# The env file is read, never sourced, so its values are not run as shell.
setting() {
  local key="$1" default="$2" value
  value="${!key:-}"
  if [ -z "$value" ]; then
    value="$(grep -E "^${key}=" "$ENV_FILE" | tail -n 1 | cut -d= -f2- | tr -d '\r' || true)"
  fi
  printf '%s' "${value:-$default}"
}

# shellcheck disable=SC2206  # split the list on spaces on purpose
FILES=(${COMPOSE_FILES:-compose.yaml compose.prod.yaml})
COMPOSE=(docker compose --env-file "$ENV_FILE")
for f in "${FILES[@]}"; do COMPOSE+=(-f "$f"); done

STORAGE="$(setting STORAGE_HOST_PATH ./data/storage)"
BACKUP_DIR="$(setting BACKUP_DIR ./backups)"
KEEP="$(setting BACKUP_KEEP_DAILY 7)"
PASSPHRASE_FILE="$(setting BACKUP_PASSPHRASE_FILE "")"

[[ "$KEEP" =~ ^[1-9][0-9]*$ ]] || die "BACKUP_KEEP_DAILY must be a positive number"
[ -n "$PASSPHRASE_FILE" ] || die "set BACKUP_PASSPHRASE_FILE (a file holding the gpg passphrase)"
[ -s "$PASSPHRASE_FILE" ] || die "passphrase file is missing or empty: $PASSPHRASE_FILE"
[ -d "$STORAGE" ] || die "storage folder not found: $STORAGE"
if [ "$(uname -s)" = Linux ]; then
  mode="$(stat -c %a "$PASSPHRASE_FILE")"
  [ "$mode" = 600 ] || [ "$mode" = 400 ] || die "passphrase file must have mode 600 (now $mode)"
fi
command -v gpg >/dev/null || die "gpg is not installed"

"${COMPOSE[@]}" ps --status running --services | grep -qx db || die "the db service is not running"

mkdir -p "$BACKUP_DIR"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT="$BACKUP_DIR/barg-$STAMP.tar.gpg"
WORK="$(mktemp -d "$BACKUP_DIR/.work-$STAMP-XXXX")"

stopped=0
start_services() {
  step "start api and worker"
  "${COMPOSE[@]}" up -d --no-deps --wait api worker
  stopped=0
}
cleanup() {
  status=$?
  rm -rf "$WORK" "$OUT.part"
  if [ "$stopped" = 1 ]; then
    # Never leave the app down because a step failed.
    start_services || printf 'backup: could not start api and worker; start them by hand\n' >&2
  fi
  [ "$status" = 0 ] || printf '\nbackup FAILED (exit %s); no bundle was written\n' "$status" >&2
}
trap cleanup EXIT

step "stop worker and api (maintenance)"
stopped=1
"${COMPOSE[@]}" stop worker api

step "pg_dump (custom format)"
# The superuser of the db image dumps the application database (ADR-004).
"${COMPOSE[@]}" exec -T db sh -c 'exec pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" --format=custom' \
  > "$WORK/db.dump"
[ -s "$WORK/db.dump" ] || die "pg_dump wrote nothing"

step "archive user files ($STORAGE)"
# Archives go through stdin/stdout: tar reads "C:/..." in -f as host:file.
tar -C "$STORAGE" -cf - . > "$WORK/storage.tar"

REVISION="$("${COMPOSE[@]}" exec -T db sh -c \
  'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -tA -c "SELECT version_num FROM alembic_version"' | tr -d '\r')"

start_services

step "bundle and encrypt"
{
  echo "created_utc=$STAMP"
  echo "alembic_revision=$REVISION"
  echo "git_commit=$(git rev-parse --short HEAD 2>/dev/null || echo unknown)"
} > "$WORK/manifest.txt"
tar -C "$WORK" -cf - manifest.txt db.dump storage.tar \
  | gpg --batch --yes --quiet --pinentry-mode loopback --passphrase-file "$PASSPHRASE_FILE" \
      --symmetric --cipher-algo AES256 --output "$OUT.part"
mv "$OUT.part" "$OUT"

step "keep the newest $KEEP bundles"
# Names carry a UTC timestamp, so name order is age order.
mapfile -t old < <(find "$BACKUP_DIR" -maxdepth 1 -type f -name 'barg-*.tar.gpg' | sort | head -n "-$KEEP")
for f in "${old[@]}"; do
  echo "remove $f"
  rm -f -- "$f"
done

printf '\nbackup OK: %s (%s bytes)\n' "$OUT" "$(wc -c < "$OUT" | tr -d ' ')"
