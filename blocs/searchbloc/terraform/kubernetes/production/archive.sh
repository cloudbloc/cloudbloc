#!/bin/sh
# Uses GNU coreutils and the Google Cloud CLI. No search or database credentials.
set -eu
umask 077

fail() {
  echo "$1" >&2
  exit 1
}

upload() {
  set -- "${SNAPSHOT_DIR:-/snapshots}"/*.snapshot
  [ "$#" -eq 1 ] && [ -f "$1" ] && [ ! -L "$1" ] || fail "Expected one regular snapshot"
  before=$(stat -c '%i:%s:%y' "$1")
  bytes=$(stat -c %s "$1")
  age=$(( $(date +%s) - $(stat -c %Y "$1") ))
  [ "$age" -ge 0 ] && [ "$age" -le 43200 ] || fail "Snapshot outside the 12-hour freshness window"
  [ "$bytes" -gt 0 ] && [ "$bytes" -le "$((MAX_MIB * 1048576))" ] || fail "Snapshot outside size budget"

  cp --no-dereference "$1" "$tmp/copy"
  [ ! -L "$tmp/copy" ] && [ "$before" = "$(stat -c '%i:%s:%y' "$1")" ] &&
    [ "$bytes" -eq "$(stat -c %s "$tmp/copy")" ] || fail "Snapshot changed during copy"
  digest=$(sha256sum "$tmp/copy")
  object="$INSTANCE-$(date -u +%Y%m%d)-${digest%% *}.snapshot"
  mv "$tmp/copy" "$tmp/$object"
  gcloud storage cp --if-generation-match=0 "$tmp/$object" "gs://$BUCKET/"
  printf 'Archived %s\n' "$object"
}

download() {
  case "$1" in
    *[!a-z0-9.-]*) fail "Expected a plain archive filename" ;;
  esac
  printf '%s\n' "$1" | grep -Eq '^[a-z0-9-]+-[0-9]{8}-[a-f0-9]{64}\.snapshot$' || fail "Invalid archive name"
  digest=${1##*-}
  gcloud storage cp "gs://$BUCKET/$1" "$tmp/copy"
  [ -s "$tmp/copy" ] && [ ! -L "$tmp/copy" ] || fail "Invalid download"
  printf '%s  %s\n' "${digest%.snapshot}" "$tmp/copy" | sha256sum --check --status || fail "Digest mismatch"
  # A hard link publishes atomically without replacing an existing restore.
  ln -T "$tmp/copy" ./restore.snapshot
}

: "${BUCKET:?Set BUCKET}"
case "${1:-}" in
  upload)   tmp=$(mktemp -d) ;;
  download) tmp=$(mktemp -d ./.restore.XXXXXXXX) ;;
  *) fail "Usage: sh archive.sh upload | download OBJECT" ;;
esac
trap 'rm -rf -- "$tmp"' EXIT
case "$1" in
  upload)   upload ;;
  download) download "${2:?Supply the trusted archive filename}" ;;
esac
