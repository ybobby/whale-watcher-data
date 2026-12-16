"""Studi sinyal: apa yang terjadi pada harga setelah HAKA/HAKI dan antrean terserap.

Dipakai agg.py. Butuh data/prices.csv (dari mac/fetch-bars.sh). Tanpa file itu, hasilnya kosong.
Definisi:
- Hari HAKA untuk saham X = hari itu alert whale beli agresif lebih banyak daripada jual agresif (HAKI sebaliknya).
- Beruntun = hari HAKA di hari bursa berturut-turut menurut kalender harga saham itu.
- Return D+n = close n hari bursa sesudahnya dibanding close hari sinyal.
- Breakout 5 hari = ada close di D+1..D+5 di atas high tertinggi 20 hari bursa sampai hari sinyal.
- Pembanding = semua hari bursa saham-saham yang sama (sejak hari pertama ambang final).
"""
import csv, os, statistics as st, collections

START = "2026-11-30"  # ambang whale final

def load_prices(path):
    P = collections.defaultdict(list)
    if not os.path.exists(path): return {}
    for r in csv.DictReader(open(path)):
        try: P[r["symbol"]].append((r["date"], float(r["high"]), float(r["close"])))
        except (ValueError, KeyError): pass
    return {s: sorted(v) for s, v in P.items() if s != "IHSG"}

def _fwd(series, i):
    """Return D+1, D+3, D+5 (persen) dan breakout 5 hari; None kalau belum ada datanya."""
    c0 = series[i][2]
    def r(n): return (series[i+n][2] / c0 - 1) * 100 if i + n < len(series) else None
    hi20 = max(h for _, h, _ in series[max(0, i-19):i+1])
    bo = None
    if i + 5 < len(series): bo = any(series[j][2] > hi20 for j in range(i+1, i+6))
    elif i + 1 < len(series): bo = any(series[j][2] > hi20 for j in range(i+1, len(series))) or None
    return r(1), r(3), r(5), bo

def run(prices, day_sym):
    """day_sym: {(symbol, date): {'buy':n,'sell':n,'absBid':n,'absOffer':n}}"""
    groups = collections.OrderedDict((k, []) for k in [
        "HAKA 1 hari", "HAKA 2 hari beruntun", "HAKA 3+ hari beruntun",
        "HAKI 1 hari", "HAKI 2+ hari beruntun",
        "Antrean beli menahan (🧽 bid)", "Tembok jual menahan (🧽 offer)", "Pembanding: semua hari"])
    examples = collections.defaultdict(list)
    for sym, ser in prices.items():
        streak_b = streak_s = 0
        for i, (d, h, c) in enumerate(ser):
            if d < START:
                continue
            ev = day_sym.get((sym, d), {})
            b, s = ev.get("buy", 0), ev.get("sell", 0)
            streak_b = streak_b + 1 if b > s else 0
            streak_s = streak_s + 1 if s > b else 0
            f = _fwd(ser, i)
            groups["Pembanding: semua hari"].append(f)
            if streak_b:
                k = "HAKA 1 hari" if streak_b == 1 else "HAKA 2 hari beruntun" if streak_b == 2 else "HAKA 3+ hari beruntun"
                groups[k].append(f); examples[k].append((sym, d, f))
            if streak_s:
                k = "HAKI 1 hari" if streak_s == 1 else "HAKI 2+ hari beruntun"
                groups[k].append(f); examples[k].append((sym, d, f))
            if ev.get("absBid", 0) > ev.get("absOffer", 0):
                groups["Antrean beli menahan (🧽 bid)"].append(f); examples["Antrean beli menahan (🧽 bid)"].append((sym, d, f))
            if ev.get("absOffer", 0) > ev.get("absBid", 0):
                groups["Tembok jual menahan (🧽 offer)"].append(f); examples["Tembok jual menahan (🧽 offer)"].append((sym, d, f))
    out = []
    for k, fs in groups.items():
        row = {"group": k, "events": len(fs)}
        for idx, name in [(0, "d1"), (1, "d3"), (2, "d5")]:
            v = [f[idx] for f in fs if f[idx] is not None]
            row[name + "_n"] = len(v)
            row[name + "_med"] = round(st.median(v), 2) if v else None
            row[name + "_up"] = round(100 * sum(x > 0 for x in v) / len(v)) if v else None
        bo = [f[3] for f in fs if f[3] is not None]
        row["bo_n"] = len(bo); row["bo_pct"] = round(100 * sum(bo) / len(bo)) if bo else None
        ex = sorted([e for e in examples.get(k, []) if e[2][1] is not None], key=lambda e: -abs(e[2][1]))[:6]
        row["examples"] = [{"s": s, "d": d, "d3": round(f[1], 1)} for s, d, f in ex]
        out.append(row)
    return out

def conclusions(rows, min_n=30):
    """Kalimat kesimpulan otomatis dari tabel studi."""
    R = {r["group"]: r for r in rows}
    base = R.get("Pembanding: semua hari")
    lines = []
    if not base or not base["d3_n"]:
        return ["Data harga belum masuk, jadi efek sinyal ke harga belum bisa dihitung."]
    def cmp(name, label):
        r = R.get(name)
        if not r or not r["d3_n"]: return
        diff_up = r["d3_up"] - base["d3_up"]
        diff_bo = (r["bo_pct"] or 0) - (base["bo_pct"] or 0)
        small = " (sampel masih kecil, n=%d, belum bisa disimpulkan)" % r["d3_n"] if r["d3_n"] < min_n else " (n=%d)" % r["d3_n"]
        arah = "lebih sering naik" if diff_up >= 5 else "lebih jarang naik" if diff_up <= -5 else "tidak jauh beda"
        lines.append(f"Setelah {label}, {r['d3_up']}% saham naik dalam 3 hari (median {r['d3_med']:+.1f}%), {arah} dibanding hari biasa {base['d3_up']}%. Breakout 5 hari {r['bo_pct']}% vs {base['bo_pct']}%{small}.")
    cmp("HAKA 3+ hari beruntun", "HAKA 3 hari beruntun")
    cmp("HAKA 2 hari beruntun", "HAKA 2 hari beruntun")
    cmp("HAKA 1 hari", "HAKA satu hari")
    cmp("HAKI 2+ hari beruntun", "HAKI 2 hari beruntun")
    cmp("Antrean beli menahan (🧽 bid)", "antrean beli besar menahan jual kecil")
    cmp("Tembok jual menahan (🧽 offer)", "tembok jual besar menahan beli kecil")
    return lines
