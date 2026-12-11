#!/usr/bin/env bash
# Daily backup of SQLite + Chroma, keep 7 days. Cron: 0 2 * * * /opt/asisten-spt/deploy/backup.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DEST="$ROOT/backups/$(date +%F)"
mkdir -p "$DEST"
if command -v sqlite3 >/dev/null; then
  sqlite3 "$ROOT/storage/app.db" ".backup '$DEST/app.db'"   # consistent copy even while the API writes
else
  cp "$ROOT/storage/app.db" "$DEST/app.db"
fi
cp -R "$ROOT/storage/chroma" "$DEST/chroma"
find "$ROOT/backups" -mindepth 1 -maxdepth 1 -type d -mtime +7 -exec rm -rf {} +
