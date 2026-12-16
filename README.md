# whale-watcher-data

Log harian `stockbit-live watch` (`~/.stockbit/whale-alerts.log`) dan generator Dashboard Whale Watcher.

- `data/whale-alerts.log` — salinan log, di-push dari Mac tiap hari bursa 16:05 WIB.
- `scripts/agg.py` — log -> data.json (buang alert ganda, rangkum per hari/saham/jam).
- `scripts/gen.py` + `scripts/tpl.html` — data.json -> index.html (SVG statis).

Build lokal: `python3 scripts/agg.py data/whale-alerts.log data.json && python3 scripts/gen.py data.json scripts/tpl.html index.html`

## Pasang di Mac (sekali saja)

```bash
git clone git@github.com:ybobby/whale-watcher-data.git ~/whale-watcher-data
cp ~/whale-watcher-data/mac/com.tradewithalfey.whalelog.plist ~/Library/LaunchAgents/
launchctl load ~/Library/LaunchAgents/com.tradewithalfey.whalelog.plist
~/whale-watcher-data/mac/push-log.sh   # uji sekali sekarang
```

Mac harus menyala dan online pukul 16:05. Kalau sedang tidur, launchd menjalankannya saat Mac bangun.

## Vercel

Repo ini sudah berisi `vercel.json` dan `build.sh`. Import repo di Vercel (framework: Other, tanpa ubah setting), lalu setiap push log dari Mac otomatis memicu build ulang dan dashboard di Vercel ikut terbarui.

## Harga harian (untuk analisa setelah sinyal)

Skrip Mac `mac/fetch-bars.sh` mengambil harga harian lewat `stockbit-batch bars` dari clone stockbit-mcp, lalu menyimpan `data/prices.csv`. Dipanggil otomatis oleh `push-log.sh` kalau ada `mac/config.local`:

```
STOCKBIT_DIR="/path/ke/clone/stockbit-mcp"
```

Jalan pertama mengisi harga sejak 1 Okt (sekitar 1 jam untuk ~290 saham). Setelah itu tiap hari cuma 14 hari terakhir. Skrip ditolak saat jam bursa.
