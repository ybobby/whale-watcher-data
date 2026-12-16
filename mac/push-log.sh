#!/bin/bash
# Dijalankan launchd tiap hari bursa 16:20 WIB: push log whale, lalu ambil harga harian.
set -euo pipefail
REPO="$HOME/whale-watcher-data"
SRC="$HOME/.stockbit/whale-alerts.log"
cd "$REPO"
[ -f "$SRC" ] || { echo "log tidak ditemukan: $SRC"; exit 1; }
git pull --quiet --rebase origin main || true
cp "$SRC" data/whale-alerts.log
git add data/whale-alerts.log
if git diff --cached --quiet; then echo "log tidak berubah"; else
  git commit --quiet -m "log $(date +%Y-%m-%d)"
  git push --quiet origin main
  echo "log terkirim $(date)"
fi
# Harga: lewati kalau STOCKBIT_DIR belum diatur.
if [ -f "$REPO/mac/config.local" ]; then "$REPO/mac/fetch-bars.sh"; else echo "lewati harga: mac/config.local belum ada"; fi
