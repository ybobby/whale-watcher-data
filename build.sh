#!/bin/sh
# Build Dashboard Whale Watcher untuk Vercel: log -> public/index.html
set -e
mkdir -p public
python3 scripts/agg.py data/whale-alerts.log /tmp/whale-data.json
python3 scripts/gen.py /tmp/whale-data.json scripts/tpl.html public/index.html
