"""Gabung file stockbit-batch bars (bars/SYMBOL/*.json) jadi satu CSV: symbol,date,open,high,low,close,volume,value,netForeign."""
import csv, json, os, sys
root, out = sys.argv[1], sys.argv[2]
rows = {}
if os.path.exists(out):
    for r in csv.DictReader(open(out)): rows[(r["symbol"], r["date"])] = r
for sym in sorted(os.listdir(root)) if os.path.isdir(root) else []:
    d = os.path.join(root, sym)
    if not os.path.isdir(d): continue
    for f in sorted(os.listdir(d)):
        if not f.endswith(".json"): continue
        try: p = json.load(open(os.path.join(d, f)))
        except ValueError: continue
        for b in p.get("bars", []):
            if not b.get("close"): continue
            rows[(sym, b["date"][:10])] = {"symbol": sym, "date": b["date"][:10], "open": b["open"], "high": b["high"], "low": b["low"],
                "close": b["close"], "volume": b.get("volume") or "", "value": b.get("value") or "", "netForeign": b.get("netForeign") or ""}
cols = ["symbol", "date", "open", "high", "low", "close", "volume", "value", "netForeign"]
with open(out, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=cols); w.writeheader()
    for k in sorted(rows): w.writerow({c: rows[k].get(c, "") for c in cols})
print(f"{len(rows)} baris harga -> {out}")
