#!/bin/bash
# Ambil harga harian (OHLC) untuk saham yang pernah muncul di log whale, lalu simpan ke data/prices.csv.
# Butuh STOCKBIT_DIR = folder clone stockbit-mcp yang sudah di-build (berisi dist/bin/stockbit-batch.js).
# Atur sekali di ~/whale-watcher-data/mac/config.local, isinya contoh:  STOCKBIT_DIR="$HOME/whale-alert"
set -euo pipefail
REPO="$HOME/whale-watcher-data"
CFG="$REPO/mac/config.local"
[ -f "$CFG" ] && . "$CFG"
: "${STOCKBIT_DIR:?Isi STOCKBIT_DIR di $CFG}"
RAW="$HOME/.stockbit/whale-bars"
MARK="$RAW/.backfill-done"
mkdir -p "$RAW"
cd "$REPO"
python3 scripts/symbols.py data/whale-alerts.log > "$RAW/symbols.txt"
TO=$(date +%Y-%m-%d)
if [ -f "$MARK" ]; then FROM=$(date -v-14d +%Y-%m-%d); else FROM="2026-10-01"; fi
echo "ambil harga $FROM s/d $TO untuk $(wc -l < "$RAW/symbols.txt" | tr -d ' ') saham"
( cd "$STOCKBIT_DIR" && node dist/bin/stockbit-batch.js bars --symbols-file "$RAW/symbols.txt" --from "$FROM" --to "$TO" --out "$RAW" )
touch "$MARK"
# IHSG untuk konteks pasar di dashboard; kalau gagal, dashboard pakai median semua saham
IFROM="$FROM"; grep -q '^IHSG,' data/prices.csv 2>/dev/null || IFROM="2026-10-01"
echo IHSG > "$RAW/index.txt"
( cd "$STOCKBIT_DIR" && node dist/bin/stockbit-batch.js bars --symbols-file "$RAW/index.txt" --from "$IFROM" --to "$TO" --out "$RAW" ) || echo "IHSG gagal diambil, dashboard pakai median saham"
python3 scripts/bars_to_csv.py "$RAW/bars" data/prices.csv
git add data/prices.csv
if git diff --cached --quiet; then echo "harga tidak berubah"; exit 0; fi
git commit --quiet -m "harga $TO"
git push --quiet origin main
echo "harga terkirim $(date)"
