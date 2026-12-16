#!/bin/bash
# Salin log whale-watcher ke repo ini lalu push. Dijalankan launchd tiap hari bursa 16:05.
set -euo pipefail
REPO="$HOME/whale-watcher-data"
SRC="$HOME/.stockbit/whale-alerts.log"
cd "$REPO"
[ -f "$SRC" ] || { echo "log tidak ditemukan: $SRC"; exit 1; }
git pull --quiet --rebase origin main || true
cp "$SRC" data/whale-alerts.log
git add data/whale-alerts.log
if git diff --cached --quiet; then echo "tidak ada perubahan"; exit 0; fi
git commit --quiet -m "log $(date +%Y-%m-%d)"
git push --quiet origin main
echo "push selesai $(date)"
