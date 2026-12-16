"""Skor kandidat swing dari perilaku whale. Harga: prices.csv kalau ada, kalau tidak harga dari teks alert."""
import json, re, collections, datetime, statistics as st, csv, os

START = "2026-11-30"; WIN = 5

def _num(x): return float(x.replace(',', '').replace('.', ''))

def features(log):
    F = collections.defaultdict(lambda: collections.Counter())
    P = collections.defaultdict(list); days = set()
    for l in open(log):
        try: e = json.loads(l)
        except Exception: continue
        if e.get('type') != 'alert' or not e.get('symbol'): continue
        t = datetime.datetime.fromisoformat(e['at'].replace('Z', '+00:00')) + datetime.timedelta(hours=7)
        d = t.date().isoformat(); s = e['symbol']; days.add(d)
        h = e.get('headline', ''); k = e['kind']; f = F[(s, d)]
        m = re.findall(r'\bat (\d[\d.,]*)\b', ' '.join(e.get('detail') or []))
        if m: P[(s, d)].append((t, _num(m[-1])))
        if k == 'whale':
            if 'aggressor buy' in h: f['haka'] += 1
            elif 'aggressor sell' in h: f['haki'] += 1
            fa = e.get('facts') or {}
            f['bv'] += fa.get('buyValue') or 0; f['sv'] += fa.get('sellValue') or 0
        elif k == 'absorption':
            f['eat_offer' if 'offer absorbed' in h else 'eat_bid'] += 1
        elif k == 'book-imbalance':
            f['bid_heavy' if 'bid-heavy' in h else 'offer_heavy'] += 1
        elif k == 'floor-locked': f['arb'] += 1
        elif k == 'band-approach' and 'ARA' in h: f['ara'] += 1
    days = sorted(x for x in days if x >= START)
    px = {k: max(v)[1] for k, v in P.items()}
    return F, days, px

def load_close(path):
    if not path or not os.path.exists(path): return None
    C = {}
    for r in csv.DictReader(open(path)):
        try: C[(r['symbol'], r['date'])] = float(r['close'])
        except Exception: pass
    return C

def score_day(F, days, i, price):
    """Skor tiap saham memakai info sampai hari days[i]."""
    win = days[max(0, i - WIN + 1): i + 1]; d = days[i]
    syms = {s for (s, dd) in F if dd in win}
    out = []
    for s in syms:
        hk = sum(F[(s, x)]['haka'] for x in win); hi = sum(F[(s, x)]['haki'] for x in win)
        hkd = sum(F[(s, x)]['haka'] > F[(s, x)]['haki'] for x in win)
        hid = sum(F[(s, x)]['haki'] > F[(s, x)]['haka'] for x in win)
        streak = 0
        for x in reversed(days[:i + 1]):
            if F[(s, x)]['haka'] > F[(s, x)]['haki']: streak += 1
            else: break
        bv = sum(F[(s, x)]['bv'] for x in win); sv = sum(F[(s, x)]['sv'] for x in win)
        eo = sum(F[(s, x)]['eat_offer'] for x in win); eb = sum(F[(s, x)]['eat_bid'] for x in win)
        bh = sum(F[(s, x)]['bid_heavy'] > 0 for x in win); oh = sum(F[(s, x)]['offer_heavy'] > 0 for x in win)
        arb = sum(F[(s, x)]['arb'] for x in win); today = F[(s, d)]
        # perubahan harga dalam jendela
        ps = [price(s, x) for x in win]; ps = [p for p in ps if p]
        run = 100 * (ps[-1] / ps[0] - 1) if len(ps) >= 2 else None
        sc = 0.0; why = []
        sc += 2 * (hkd - hid)
        if hkd: why.append(f"HAKA dominan {hkd} dari {len(win)} hari")
        if hid: why.append(f"HAKI dominan {hid} hari")
        if streak >= 2: sc += streak; why.append(f"HAKA beruntun {streak} hari")
        if bv + sv > 0:
            r = bv / (bv + sv); sc += 4 * (r - 0.5)
        if today['haka'] > today['haki']: sc += 1.5; why.append("HAKA dominan hari ini")
        elif today['haki'] > today['haka']: sc -= 1.5
        sc += 0.5 * min(eo, 6) - 0.5 * min(eb, 6)
        if eo >= 2: why.append(f"penjual di offer dimakan {eo}x")
        if eb >= 2: why.append(f"bid dimakan jual kecil {eb}x")
        sc += 0.5 * (bh - oh)
        if arb: sc -= 3; why.append("pernah terkunci ARB")
        if run is not None:
            if run > 15: sc -= 3; why.append(f"sudah naik {run:.0f}% dalam {len(win)} hari")
            elif -8 <= run <= 5 and hkd >= 2: sc += 1.5; why.append("harga belum lari")
        out.append({'s': s, 'score': round(sc, 1), 'hk': hk, 'hi': hi, 'hkd': hkd, 'hid': hid, 'streak': streak,
                    'bv': bv, 'sv': sv, 'eo': eo, 'eb': eb, 'run': None if run is None else round(run, 1),
                    'px': price(s, d), 'why': why})
    return sorted(out, key=lambda r: -r['score'])

SIGNALS = [
    ('haka+eat_offer', 'HAKA dominan + offer dimakan beli kecil', lambda f: f['haka'] > f['haki'] and f['eat_offer'] > 0),
    ('buyval', 'Nilai HAKA ≥ 3x HAKI dan ≥ Rp 2 M', lambda f: f['bv'] > 3 * f['sv'] and f['bv'] >= 2e9),
    ('haka2', 'HAKA ≥ 2x tanpa HAKI', lambda f: f['haka'] >= 2 and f['haki'] == 0),
    ('haka', 'HAKA dominan', lambda f: f['haka'] > f['haki']),
    ('eat_offer', 'Offer dimakan beli kecil ≥ 2x', lambda f: f['eat_offer'] >= 2),
    ('haka+bid', 'HAKA dominan + bid tebal', lambda f: f['haka'] > f['haki'] and f['bid_heavy'] > 0),
    ('eat_bid', 'Bid dimakan jual kecil ≥ 2x', lambda f: f['eat_bid'] >= 2),
    ('haki', 'HAKI dominan', lambda f: f['haki'] > f['haka']),
]

def run(log, prices_path=None):
    F, days, px = features(log)
    C = load_close(prices_path)
    src = 'close' if C else 'alert'
    price = (lambda s, d: C.get((s, d))) if C else (lambda s, d: px.get((s, d)))
    def fwd(s, i, H):
        p0 = price(s, days[i])
        if not p0 or i + H >= len(days): return None
        for k in range(i + H, i, -1):
            p = price(s, days[k])
            if p: return 100 * (p / p0 - 1)
            if C: return None
        return None
    R = collections.defaultdict(lambda: {1: [], 3: []})
    for i, d in enumerate(days):
        for (s, dd), f in list(F.items()):
            if dd != d: continue
            tags = ['all'] + [k for k, _, fn in SIGNALS if fn(f)]
            for H in (1, 3):
                v = fwd(s, i, H)
                if v is not None:
                    for t in tags: R[t][H].append(v)
    def stat(v):
        if not v: return None
        return {'n': len(v), 'up': round(100 * sum(x > 0 for x in v) / len(v)), 'med': round(st.median(v), 2)}
    base = {H: stat(R['all'][H]) for H in (1, 3)}
    baseS = {str(H): v for H, v in base.items()}
    sig = []
    for k, name, fn in SIGNALS:
        a, b = stat(R[k][1]), stat(R[k][3])
        edge = 0.0
        if a and a['n'] >= 15: edge += a['up'] - base[1]['up']
        if b and b['n'] >= 15: edge += b['up'] - base[3]['up']
        sig.append({'k': k, 'name': name, 'd1': a, 'd3': b, 'edge': round(edge, 1)})
    E = {x['k']: x['edge'] for x in sig}
    # kandidat hari terakhir
    i = len(days) - 1; d = days[i]; win = days[max(0, i - WIN + 1): i + 1]
    cand = []
    for (s, dd), f in list(F.items()):
        if dd != d: continue
        tags = [k for k, _, fn in SIGNALS if fn(f)]
        sc = sum(E[t] for t in tags)
        streak = 0
        for x in reversed(days[:i + 1]):
            if F[(s, x)]['haka'] > F[(s, x)]['haki']: streak += 1
            else: break
        hkd = sum(F[(s, x)]['haka'] > F[(s, x)]['haki'] for x in win)
        hid = sum(F[(s, x)]['haki'] > F[(s, x)]['haka'] for x in win)
        sc += 2 * (hkd - hid)
        ps = [price(s, x) for x in win]; ps = [p for p in ps if p]
        run_ = 100 * (ps[-1] / ps[0] - 1) if len(ps) >= 2 else None
        why = [n for k, n, fn in SIGNALS if k in tags and E[k] > 0]
        risk = [n for k, n, fn in SIGNALS if k in tags and E[k] < 0]
        if streak >= 2: why.append(f'HAKA beruntun {streak} hari')
        if hid: risk.append(f'HAKI dominan {hid} dari {len(win)} hari terakhir')
        if f['arb'] or any(F[(s, x)]['arb'] for x in win): sc -= 10; risk.append('pernah terkunci ARB minggu ini')
        if run_ is not None and run_ > 15: sc -= 8; risk.append(f'sudah naik {run_:.0f}% dalam {len(win)} hari')
        cand.append({'s': s, 'score': round(sc, 1), 'why': why, 'risk': risk, 'run': None if run_ is None else round(run_, 1),
                     'px': price(s, d), 'hk': f['haka'], 'hi': f['haki'], 'bv': f['bv'], 'sv': f['sv'], 'streak': streak})
    cand.sort(key=lambda r: -r['score'])
    return {'day': d, 'src': src, 'base': baseS, 'signals': sig, 'top': [c for c in cand if c['score'] > 0][:8],
            'avoid': [c for c in cand if c['score'] < -10][:8], 'ndays': len(days)}

if __name__ == '__main__':
    import sys
    r = run(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
    print(r['base']); [print(x) for x in r['signals']]
    for x in r['top']: print(x['s'], x['score'], x['run'], x['why'], x['risk'])
    print('avoid', [(x['s'], x['score'], x['risk']) for x in r['avoid']])
