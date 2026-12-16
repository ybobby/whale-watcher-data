"""Harga perkiraan dari teks alert ("... at 1605"). Bukan harga penutupan."""
import json, re, collections, datetime, statistics as st

START = "2026-11-30"

def _num(x): return float(x.replace(',', '').replace('.', ''))

def run(log):
    P = collections.defaultdict(list); W = []; days = set()
    for l in open(log):
        try: e = json.loads(l)
        except Exception: continue
        if e.get('type') != 'alert' or not e.get('symbol'): continue
        t = datetime.datetime.fromisoformat(e['at'].replace('Z', '+00:00')) + datetime.timedelta(hours=7)
        d = t.date().isoformat(); days.add(d)
        m = re.findall(r'\bat (\d[\d.,]*)\b', ' '.join(e.get('detail') or []))
        if m: P[(e['symbol'], d)].append((t, _num(m[-1])))
        if e['kind'] == 'whale':
            h = e['headline']; dr = 'buy' if 'aggressor buy' in h else 'sell' if 'aggressor sell' in h else None
            if dr: W.append((e['symbol'], d, dr, _num(m[0]) if m else None))
    days = sorted(x for x in days if x >= START)
    last = lambda s, d: max(P[(s, d)])[1] if P.get((s, d)) else None
    agg = collections.defaultdict(lambda: [0, 0])
    for s, d, dr, p in W:
        if d >= START: agg[(s, d)][0 if dr == 'buy' else 1] += 1
    def major(s, d):
        b, se = agg.get((s, d), (0, 0))
        return 'HAKA' if b > se else 'HAKI' if se > b else ('2 arah' if b else None)
    # perubahan harga per (saham, hari) dibanding hari terakhir harga terlihat sebelumnya
    chg = {}; prevpx = {}
    for d in days:
        for s in {k[0] for k in P if k[1] == d}:
            px = last(s, d)
            if s in prevpx: chg[(s, d)] = 100 * (px / prevpx[s][1] - 1)
            prevpx[s] = (d, px)
    groups = collections.defaultdict(list)
    for (s, d) in agg:
        dr = major(s, d)
        if dr not in ('HAKA', 'HAKI'): continue
        if (s, d) in chg: groups[dr + '|same'].append(chg[(s, d)])
        i = days.index(d)
        if i + 1 < len(days) and (s, days[i + 1]) in chg: groups[dr + '|next'].append(chg[(s, days[i + 1])])
    def stat(v):
        if not v: return None
        return {'n': len(v), 'up': round(100 * sum(x > 0 for x in v) / len(v)), 'down': round(100 * sum(x < 0 for x in v) / len(v)),
                'med': round(st.median(v), 2), 'mean': round(st.mean(v), 2)}
    stats = {k: stat(v) for k, v in groups.items()}
    # grid emiten x hari
    wd = collections.Counter(s for (s, d) in agg)
    top = [s for s, c in wd.most_common() if c >= 3][:25]
    grid = []
    for s in top:
        cells = []
        for d in days:
            b, se = agg.get((s, d), (0, 0))
            cells.append({'d': d, 'b': b, 's': se, 'px': last(s, d), 'chg': round(chg[(s, d)], 1) if (s, d) in chg else None})
        pxs = [c['px'] for c in cells if c['px']]
        tot = round(100 * (pxs[-1] / pxs[0] - 1), 1) if len(pxs) >= 2 else None
        grid.append({'s': s, 'cells': cells, 'b': sum(c['b'] for c in cells), 'sx': sum(c['s'] for c in cells), 'tot': tot})
    return {'days': days, 'stats': stats, 'grid': grid}
