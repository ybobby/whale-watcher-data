"""Bukti dan watchlist dari log whale + harga penutupan (data/prices.csv)."""
import json, re, csv, os, math, datetime, collections, statistics as st

START = "2026-11-30"

def _num(x): return float(x.replace(',', '').replace('.', ''))
def _wib(s): return datetime.datetime.fromisoformat(s.replace('Z', '+00:00')) + datetime.timedelta(hours=7)

def load_log(log):
    F = collections.defaultdict(collections.Counter); first = {}
    for l in open(log):
        try: e = json.loads(l)
        except Exception: continue
        if e.get('type') != 'alert' or not e.get('symbol'): continue
        t = _wib(e['at']); d = t.date().isoformat(); s = e['symbol']; h = e.get('headline', ''); k = e['kind']; f = F[(s, d)]
        if k == 'whale':
            dr = 'haka' if 'aggressor buy' in h else 'haki' if 'aggressor sell' in h else None
            if not dr: continue
            f[dr] += 1
            if t.hour >= 14: f[dr + '_sore'] += 1
            fa = e.get('facts') or {}
            f['bv'] += fa.get('buyValue') or 0; f['sv'] += fa.get('sellValue') or 0
            m = re.findall(r'\bat (\d[\d.,]*)\b', ' '.join(e.get('detail') or []))
            if m and (s, d, dr) not in first: first[(s, d, dr)] = _num(m[0])
        elif k == 'absorption':
            # offer diisi ulang = penjual besar menahan; bid diisi ulang = pembeli besar menahan
            f['wall_sell' if 'offer absorbed' in h else 'wall_buy'] += 1
        elif k == 'book-imbalance':
            f['book_bid' if 'bid-heavy' in h else 'book_offer'] += 1
        elif k == 'floor-locked': f['arb'] += 1
    return F, first

def load_prices(path):
    D = collections.defaultdict(dict)
    if not path or not os.path.exists(path): return None
    for r in csv.DictReader(open(path)):
        try: D[r['symbol']][r['date']] = {k: float(r[k]) for k in ('open', 'high', 'low', 'close')}
        except Exception: pass
    return D

def dom(f, side): return f[side] > f['haki' if side == 'haka' else 'haka']

SIGNALS = [
    ('haka', 'HAKA dominan', lambda f: dom(f, 'haka')),
    ('haka_big', 'HAKA dominan, nilai ≥ Rp 1 M', lambda f: dom(f, 'haka') and f['bv'] >= 1e9),
    ('haka_sore', 'HAKA dominan di sore hari', lambda f: dom(f, 'haka') and f['haka_sore'] > f['haki_sore']),
    ('haka_wallbuy', 'HAKA dominan + pembeli besar menahan bid', lambda f: dom(f, 'haka') and f['wall_buy'] > 0),
    ('haka_bookbid', 'HAKA dominan + antrean bid tebal', lambda f: dom(f, 'haka') and f['book_bid'] > 0),
    ('wall_buy', 'Pembeli besar menahan bid', lambda f: f['wall_buy'] >= 2),
    ('wall_sell', 'Penjual besar menahan offer', lambda f: f['wall_sell'] >= 2),
    ('haki', 'HAKI dominan', lambda f: dom(f, 'haki')),
    ('haki_sore', 'HAKI dominan di sore hari', lambda f: f['haki_sore'] > f['haka_sore']),
]

def verdict(x):
    """x: stat D+3 dan D+1 excess."""
    a, b = x.get('d1'), x.get('d3')
    if not b or b['n'] < 25: return 'Data belum cukup', 'muted'
    if b['t'] >= 2 and b['n'] >= 60: return 'Terbukti unggul', 'pos'
    if b['t'] <= -2 or (a and a['t'] <= -2): return 'Cenderung lebih buruk', 'neg'
    if b['t'] >= 1.5: return 'Menjanjikan, belum pasti', 'warn'
    return 'Belum terbukti', 'muted'

def run(log, prices_path):
    F, first = load_log(log)
    F = dict(F); F0 = collections.Counter()
    P = load_prices(prices_path)
    IX = P.pop('IHSG', None) if P else None
    days = sorted({d for (_, d) in F if d >= START})
    if not P:
        return {'ready': False, 'day': days[-1] if days else None}
    cal = sorted({d for s in P for d in P[s]}); ix = {d: i for i, d in enumerate(cal)}
    def close(s, d): return (P.get(s) or {}).get(d, {}).get('close')
    def ret(s, d, H):
        i = ix.get(d)
        if i is None or i + H >= len(cal): return None
        a, b = close(s, d), close(s, cal[i + H])
        return None if not a or not b else 100 * (b / a - 1)
    mkt = {}
    for d in cal:
        for H in (1, 3, 5):
            v = [r for r in (ret(s, d, H) for s in P) if r is not None]
            if v: mkt[(d, H)] = st.median(v)
    # konteks pasar: IHSG kalau ada, kalau belum pakai indeks dari median perubahan harian semua saham
    M = {}
    if IX and len(IX) > 5:
        refname = 'IHSG'; M = {d: IX[d]['close'] for d in cal if d in IX and IX[d].get('close')}
    else:
        refname = 'Median saham'; M[cal[0]] = 100.0
        for i in range(1, len(cal)):
            M[cal[i]] = M[cal[i - 1]] * (1 + mkt.get((cal[i - 1], 1), 0) / 100)
    def rr(a, b): return round(100 * (M[b] / M[a] - 1), 2) if a in M and b in M else None
    refday = {cal[i]: rr(cal[i - 1], cal[i]) for i in range(1, len(cal))}
    # bukti: return berlebih vs median semua saham
    R = collections.defaultdict(lambda: {1: [], 3: [], 5: []})
    for (s, d), f in F.items():
        if d < START: continue
        tags = ['all'] + [k for k, _, fn in SIGNALS if fn(f)]
        for H in (1, 3, 5):
            r = ret(s, d, H)
            if r is None or (d, H) not in mkt: continue
            for t in tags: R[t][H].append(r - mkt[(d, H)])
    def stat(v):
        if len(v) < 3: return None
        m = st.mean(v); se = st.stdev(v) / math.sqrt(len(v)) or 1e-9
        return {'n': len(v), 'beat': round(100 * sum(x > 0 for x in v) / len(v)), 'ex': round(m, 2), 't': round(m / se, 1)}
    ev = []
    for k, name, _ in SIGNALS:
        x = {'k': k, 'name': name, 'd1': stat(R[k][1]), 'd3': stat(R[k][3]), 'd5': stat(R[k][5])}
        x['verdict'], x['tone'] = verdict(x); ev.append(x)
    base = {'d1': stat(R['all'][1]), 'd3': stat(R['all'][3]), 'd5': stat(R['all'][5])}
    # entry di harga alert (gaya BSJP)
    ent = collections.defaultdict(list)
    for (s, d, dr), p in first.items():
        f = F.get((s, d), F0)
        if d < START or not dom(f, dr): continue
        i = ix.get(d)
        if i is None or i + 1 >= len(cal): continue
        n1 = (P.get(s) or {}).get(cal[i + 1])
        if not n1: continue
        sore = f[dr + '_sore'] > 0
        for g in (dr.upper(), dr.upper() + (' sore' if sore else ' pagi-siang')):
            ent[g].append((100 * (n1['close'] / p - 1), 100 * (n1['high'] / p - 1)))
    entry = []
    for g in ('HAKA', 'HAKA sore', 'HAKA pagi-siang', 'HAKI', 'HAKI sore', 'HAKI pagi-siang'):
        v = ent.get(g) or []
        if len(v) < 5: continue
        c = [a for a, _ in v]; h = [b for _, b in v]
        entry.append({'g': g, 'n': len(v), 'up': round(100 * sum(x > 0 for x in c) / len(c)), 'down': round(100 * sum(x < 0 for x in c) / len(c)),
                      'med': round(st.median(c), 2), 'high_med': round(st.median(h), 2), 'high2': round(100 * sum(x >= 2 for x in h) / len(h))})
    def lists_for(k):
        d = days[k]; i = ix.get(d); win = days[max(0, k - 4): k + 1]
        wl = []; avoid = []
        for (s, dd), f in list(F.items()):
            if dd != d: continue
            c = close(s, d)
            hist = [close(s, x) for x in cal[max(0, i - 19): i + 1]] if i is not None else []
            hist = [x for x in hist if x]
            ma20 = st.mean(hist) if len(hist) >= 10 else None
            hi20 = max(((P.get(s) or {}).get(x, {}).get('high', 0) for x in cal[max(0, i - 20): i]), default=0) if i else 0
            c5 = close(s, cal[i - 5]) if i and i >= 5 else None
            run5 = 100 * (c / c5 - 1) if c and c5 else None
            hkd = sum(dom(F.get((s, x), F0), 'haka') for x in win); hid = sum(dom(F.get((s, x), F0), 'haki') for x in win)
            arb = any(F.get((s, x), F0)['arb'] for x in win)
            checks = [
                ('HAKA dominan hari ini', dom(f, 'haka')),
                ('Nilai HAKA ≥ Rp 1 M', f['bv'] >= 1e9),
                (f'HAKA dominan {hkd} dari 5 hari', hkd >= 2),
                ('Tidak ada HAKI dominan 5 hari', hid == 0),
                ('Harga di atas rata-rata 20 hari', bool(c and ma20 and c > ma20)),
                ('Dekat harga tertinggi 20 hari', bool(c and hi20 and c >= 0.95 * hi20)),
            ]
            flags = []
            if arb: flags.append('Pernah terkunci ARB minggu ini')
            if run5 is not None and run5 > 15: flags.append(f'Sudah naik {run5:.0f}% dalam 5 hari')
            if f['haki_sore'] > f['haka_sore']: flags.append('HAKI dominan di sore hari')
            if f['wall_sell'] >= 2: flags.append('Penjual besar menahan offer')
            sc = sum(ok for _, ok in checks)
            row = {'s': s, 'score': sc, 'checks': checks, 'flags': flags, 'close': c, 'run5': None if run5 is None else round(run5, 1),
                   'bv': f['bv'], 'sv': f['sv'], 'hk': f['haka'], 'hi': f['haki']}
            if dom(f, 'haka') and not arb and sc >= 4: wl.append(row)
            elif dom(f, 'haki') and (f['haki_sore'] > f['haka_sore'] or hid >= 2): avoid.append(row)
        wl.sort(key=lambda r: (-r['score'], len(r['flags']), -r['bv']))
        avoid.sort(key=lambda r: -r['sv'])
        return wl, avoid
    proven = {x['k'] for x in ev if x['tone'] == 'pos'}
    SIGF = {k: fn for k, _, fn in SIGNALS}
    def tier(s, d):
        f = F.get((s, d), F0)
        hit = [n for k, n, fn in SIGNALS if k in proven and fn(f)]
        return ('sinyal', hit) if hit else ('pantau', [])
    wl, avoid = lists_for(len(days) - 1)
    for r in wl: r['tier'], r['proven'] = tier(r['s'], days[-1])
    # pelacakan: daftar pantau tiap hari, 10 hari bursa ke depan
    track = []; agg = collections.defaultdict(list)
    for k in range(len(days)):
        d = days[k]; i0 = ix.get(d)
        if i0 is None: continue
        w, _ = lists_for(k)
        for r in w[:8]:
            c0 = close(r['s'], d)
            if not c0: continue
            path = []; hi = None
            for h in range(1, 11):
                if i0 + h >= len(cal): break
                c = close(r['s'], cal[i0 + h]); hh = (P.get(r['s']) or {}).get(cal[i0 + h], {}).get('high')
                if not c: break
                mret = st.median([x for x in (ret(s2, d, h) for s2 in P) if x is not None])
                lo = (P.get(r['s']) or {}).get(cal[i0 + h], {}).get('low')
                path.append({'h': h, 'c': c, 'hi': hh, 'lo': lo, 'r': round(100 * (c / c0 - 1), 2), 'x': round(100 * (c / c0 - 1) - mret, 2)})
                if hh: hi = max(hi or 0, 100 * (hh / c0 - 1))
            for pnt in path:
                if pnt['h'] in (1, 3, 5, 10): agg[pnt['h']].append(pnt['x'])
            track.append({'d': d, 's': r['s'], 'score': r['score'], 'tier': tier(r['s'], d)[0], 'c0': c0, 'path': path,
                          'max': None if hi is None else round(hi, 1)})
    def st2(v):
        if len(v) < 3: return {'n': len(v)}
        m = st.mean(v); se = st.stdev(v) / math.sqrt(len(v)) or 1e-9
        return {'n': len(v), 'beat': round(100 * sum(x > 0 for x in v) / len(v)), 'ex': round(m, 2), 't': round(m / se, 1)}
    trackSum = {str(h): st2(agg[h]) for h in (1, 3, 5, 10)}
    # kapan keluar: tahan n hari vs aturan target/stop (hanya yang sudah 10 hari penuh untuk aturan)
    hold = []
    for h in range(1, 11):
        v = [p for t in track for p in t['path'] if p['h'] == h]
        if len(v) >= 3:
            hold.append({'h': h, 'n': len(v), 'win': round(100 * sum(p['r'] > 0 for p in v) / len(v)), 'avg': round(st.mean(p['r'] for p in v), 2),
                         'x': round(st.mean(p['x'] for p in v), 2)})
    rules = []
    full = [t for t in track if len(t['path']) == 10]
    for tp in (3, 5, 8, 10):
        for sl in (3, 5, 8):
            res = []; days_held = []
            for t in full:
                out = None
                for p in t['path']:
                    lo = 100 * (p['lo'] / t['c0'] - 1) if p['lo'] else p['r']; hi_ = 100 * (p['hi'] / t['c0'] - 1) if p['hi'] else p['r']
                    if lo <= -sl: out = (-sl, p['h']); break
                    if hi_ >= tp: out = (tp, p['h']); break
                if out is None: out = (t['path'][-1]['r'], 10)
                res.append(out[0]); days_held.append(out[1])
            if res:
                rules.append({'tp': tp, 'sl': sl, 'n': len(res), 'win': round(100 * sum(x > 0 for x in res) / len(res)), 'avg': round(st.mean(res), 2),
                              'days': round(st.mean(days_held), 1)})
    rules.sort(key=lambda r: -r['avg'])
    t5 = trackSum['5']; wl_proven = t5.get('n', 0) >= 60 and t5.get('t', 0) >= 2
    if wl_proven:
        for r in wl:
            if r['score'] == 6 and not r['flags']: r['tier'] = 'sinyal'; r['proven'] = r['proven'] + ['Daftar pantau 6/6 terbukti unggul']
    # grid harga emiten x hari (close asli)
    cnt = collections.Counter(s for (s, x) in F if x >= START and (F[(s, x)]['haka'] or F[(s, x)]['haki']))
    gd = days[-10:]; grid = []
    for s, _ in cnt.most_common(30):
        cells = []
        for x in gd:
            f = F.get((s, x)) or collections.Counter(); j = ix.get(x)
            ch = None
            if j and close(s, x) and close(s, cal[j - 1]): ch = round(100 * (close(s, x) / close(s, cal[j - 1]) - 1), 1)
            cells.append({'d': x, 'b': f['haka'], 's': f['haki'], 'chg': ch})
        j0 = ix.get(gd[0]); a, b = (close(s, cal[j0 - 1]) if j0 else close(s, gd[0])), close(s, gd[-1])
        grid.append({'s': s, 'cells': cells, 'tot': round(100 * (b / a - 1), 1) if a and b else None,
                     'b': sum(c['b'] for c in cells), 'sx': sum(c['s'] for c in cells)})
    refPath = {}
    for t in track:
        if t['d'] in refPath: continue
        i0 = ix[t['d']]; refPath[t['d']] = [rr(t['d'], cal[i0 + h]) for h in range(1, 11) if i0 + h < len(cal)]
    j0 = ix.get(gd[0]) if gd else None
    gridRef = {'cells': [refday.get(x) for x in gd], 'tot': rr(cal[j0 - 1], gd[-1]) if j0 else None}
    mk = [{'d': x, 'm': round(mkt[(cal[ix[x] - 1], 1)], 2)} for x in days if x in ix and ix[x] > 0 and (cal[ix[x] - 1], 1) in mkt]
    return {'ready': True, 'day': d, 'priceLast': cal[-1], 'nsym': len(P), 'ndays': len(days), 'evidence': ev, 'base': base,
            'entry': entry, 'watch': wl[:8], 'track': track, 'trackSum': trackSum, 'hold': hold, 'rules': rules, 'wlProven': wl_proven, 'avoid': avoid[:10], 'grid': grid, 'gridDays': gd, 'market': mk, 'refName': refname, 'refDay': refday, 'refPath': refPath, 'gridRef': gridRef}

if __name__ == '__main__':
    import sys
    r = run(sys.argv[1], sys.argv[2])
    for x in r['evidence']: print(x['name'], x['d1'], x['d3'], x['verdict'])
    print(r['base']); [print(e) for e in r['entry']]
    for w in r['watch']: print(w['s'], w['score'], w['run5'], [c for c, ok in w['checks'] if ok], w['flags'])
    print('avoid', [(a['s'], a['flags']) for a in r['avoid']])
    print(r['market'])
