#!/usr/bin/env bash
# Restore a bundle written by scripts/backup.sh (P9-T01, ADR-009).
#
# Usage (in bash / Git Bash):  scripts/restore.sh [--yes] BUNDLE.tar.gpg
#
# THIS REPLACES THE WHOLE DATABASE AND THE WHOLE USER FILES FOLDER of the
# selected stack with the contents of the bundle. It asks first unless --yes
# is given.
#
# Steps (ADR-009):
#   1. decrypt and unpack the bundle into a temporary folder (nothing is
#      touched if the bundle or the passphrase is wrong)
#   2. stop worker and api
#   3. pg_restore --clean --if-exists in one transaction
#   4. replace the STORAGE_HOST_PATH folder with the archive
#   5. run migrate (the bundle may come from an older release)
#   6. start api and worker and wait until they are healthy
#
# Settings are the same as scripts/backup.sh: ENV_FILE, COMPOSE_FILES,
# COMPOSE_PROJECT_NAME, STORAGE_HOST_PATH, BACKUP_PASSPHRASE_FILE.
# The target stack must use the same APP_DB_USER as the backed-up one, since
# the restored tables are owned by that role (ADR-004).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

step() { printf '\n==> %s\n' "$1"; }
die() { printf 'restore: %s\n' "$1" >&2; exit 1; }

ASSUME_YES=0
if [ "${1:-}" = --yes ]; then ASSUME_YES=1; shift; fi
[ $# = 1 ] || die "usage: scripts/restore.sh [--yes] BUNDLE.tar.gpg"
BUNDLE="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
[ -f "$BUNDLE" ] || die "bundle not found: $1"
cd "$ROOT"

ENV_FILE="${ENV_FILE:-.env}"
[ -f "$ENV_FILE" ] || die "env file not found: $ENV_FILE"

# Same lookup as scripts/backup.sh: environment, then env file, then default.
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
PASSPHRASE_FILE="$(setting BACKUP_PASSPHRASE_FILE "")"
[ -n "$PASSPHRASE_FILE" ] || die "set BACKUP_PASSPHRASE_FILE (a file holding the gpg passphrase)"
[ -s "$PASSPHRASE_FILE" ] || die "passphrase file is missing or empty: $PASSPHRASE_FILE"
command -v gpg >/dev/null || die "gpg is not installed"

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

step "decrypt and unpack $(basename "$BUNDLE")"
gpg --batch --quiet --pinentry-mode loopback --passphrase-file "$PASSPHRASE_FILE" \
    --decrypt "$BUNDLE" | tar -C "$WORK" -xf -
for f in manifest.txt db.dump storage.tar; do
  [ -s "$WORK/$f" ] || die "bundle has no $f"
done
cat "$WORK/manifest.txt"

project="$("${COMPOSE[@]}" config --format json | grep -m1 -o '"name": *"[^"]*"' | cut -d'"' -f4)"
if [ "$ASSUME_YES" != 1 ]; then
  printf '\nThis replaces ALL data of compose project "%s" (database and %s).\n' "$project" "$STORAGE"
  read -r -p "Type the project name to continue: " answer
  [ "$answer" = "$project" ] || die "cancelled; nothing was changed"
fi

step "make sure db is up"
"${COMPOSE[@]}" up -d --no-deps --wait db

step "stop worker and api"
"${COMPOSE[@]}" stop worker api
# From here a failure leaves api and worker stopped on purpose: the data may
# be half restored and must not be served.
trap 'rm -rf "$WORK"; printf "\nrestore FAILED; api and worker stay stopped. Fix the cause and run the restore again.\n" >&2' EXIT

step "pg_restore --clean --if-exists (one transaction)"
"${COMPOSE[@]}" exec -T db sh -c \
  'exec pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists --single-transaction --exit-on-error' \
  < "$WORK/db.dump"

step "replace user files ($STORAGE)"
mkdir -p "$STORAGE"
find "$STORAGE" -mindepth 1 -delete
tar -C "$STORAGE" -xf - < "$WORK/storage.tar"
# On a Linux server the files must belong to the user the api image runs as
# (backend/Dockerfile); a bundle made on another machine, such as the
# Windows laptop, carries that machine's owners. Only root can change them.
if [ "$(uname -s)" = Linux ] && [ "$(id -u)" = 0 ]; then
  owner="$("${COMPOSE[@]}" run --rm --no-deps -T --entrypoint sh api -c 'echo "$(id -u):$(id -g)"' | tr -d '\r')"
  [[ "$owner" =~ ^[0-9]+:[0-9]+$ ]] || die "could not read the app user of the api image"
  chown -R "$owner" "$STORAGE"
fi

step "migrate"
"${COMPOSE[@]}" run --rm migrate

step "start api and worker"
"${COMPOSE[@]}" up -d --no-deps --wait api worker

trap 'rm -rf "$WORK"' EXIT
printf '\nrestore OK from %s\n' "$BUNDLE"
