"""data.json -> public/index.html. Tampilan bersih, tanpa skrip."""
import json, sys, html, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import insight as INS

D = json.load(open(sys.argv[1])); OUT = sys.argv[2]
I = D.get('insight') or {'ready': False}
E = html.escape
BULAN = 'Jan Feb Mar Apr Mei Jun Jul Agu Sep Okt Nov Des'.split()
def dl(d): return f"{int(d[8:])} {BULAN[int(d[5:7]) - 1]}"
def idr(v):
    a = abs(v)
    if a >= 1e12: return f"Rp {a/1e12:.1f} T".replace('.', ',')
    if a >= 1e9: return f"Rp {a/1e9:.1f} M".replace('.', ',')
    if a >= 1e6: return f"Rp {a/1e6:.0f} jt"
    return f"Rp {a:,.0f}".replace(',', '.')
def pct(v, sign=True):
    if v is None: return '–'
    return (f"{v:+.1f}%" if sign else f"{v:.0f}%").replace('.', ',')
def num(v): return f"{int(round(v)):,}".replace(',', '.') if v else '–'
def cls(v): return '' if v is None or abs(v) < 0.05 else ('pos' if v > 0 else 'neg')

P = INS.load_prices(os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), 'prices.csv')) if False else None
PP = INS.load_prices(sys.argv[3]) if len(sys.argv) > 3 else None
def chg(s, d):
    if not PP or s not in PP: return None
    ds = sorted(PP[s]); 
    if d not in PP[s]: return None
    i = ds.index(d)
    if i == 0: return None
    return 100 * (PP[s][d]['close'] / PP[s][ds[i - 1]]['close'] - 1)

day = D['daily'][-1]
proven = [x for x in I.get('evidence', []) if x['tone'] == 'pos']

# ---------- HARI INI ----------
def lead():
    if not I['ready']:
        return 'Harga penutupan belum masuk, jadi sinyal belum bisa diuji. Daftar di bawah hanya berdasarkan perilaku whale.'
    if proven:
        return 'Sinyal yang sudah terbukti unggul: ' + ', '.join(x['name'] for x in proven) + '.'
    n = I['ndays']
    return (f"Dari {n} hari bursa yang terekam, belum ada sinyal whale yang terbukti mengalahkan pasar. "
            "Daftar pantau di bawah adalah saham dengan perilaku whale paling kuat hari ini, belum sinyal beli.")

def watch_rows(rows, kind):
    if not rows: return f'<p class="empty">{"Tidak ada saham yang memenuhi minimal 4 dari 6 syarat hari ini." if kind=="w" else "Tidak ada."}</p>'
    o = []
    for r in rows:
        if kind == 'w':
            dots = ''.join(f'<i class="dot {"on" if ok else ""}" title="{E(t)}"></i>' for t, ok in r['checks'])
            okt = ''.join(f'<li>{E(t)}</li>' for t, ok in r['checks'] if ok)
            fl = ''.join(f'<li class="warn">{E(t)}</li>' for t in r['flags'])
            o.append(f'<details class="row"><summary><span class="tk">{r["s"]}{" <span class=\"star\">●</span>" if r.get("tier")=="sinyal" else ""}</span><span class="dots">{dots}</span><span class="m">{r["score"]}/6</span>'
                     f'<span class="px">{num(r["close"])}</span><span class="ch {cls(r["run5"])}">{pct(r["run5"])}</span></summary>'
                     f'<div class="body"><p class="meta" style="margin:0 0 6px"><span class="pill {"pos" if r.get("tier")=="sinyal" else ""}">{"Sinyal beli" if r.get("tier")=="sinyal" else "Daftar pantau"}</span>{" " + E(", ".join(r.get("proven") or [])) if r.get("proven") else ""}</p><ul class="ok">{okt}</ul>{"<ul>"+fl+"</ul>" if fl else ""}<p class="meta">Hari ini {r["hk"]} HAKA ({idr(r["bv"])}) dan {r["hi"]} HAKI ({idr(r["sv"])}).</p></div></details>')
        else:
            why = ', '.join(r['flags']) or 'HAKI dominan 2 hari atau lebih dalam 5 hari'
            o.append(f'<div class="row flat"><span class="tk">{r["s"]}</span><span class="why">{E(why)}</span><span class="px">{num(r["close"])}</span><span class="ch {cls(r["run5"])}">{pct(r["run5"])}</span></div>')
    return ''.join(o)

tot = day['buy'] + day['sell']
mk_today = I['market'][-1]['m'] if I.get('market') else None
stats = f'''<div class="stats">
<div><span class="l">Pasar {dl(day["day"])}</span><span class="v {cls(mk_today)}">{pct(mk_today)}</span><span class="s">median perubahan 287 saham</span></div>
<div><span class="l">Whale hari ini</span><span class="v">{day["buy"]} <small>HAKA</small> · {day["sell"]} <small>HAKI</small></span><span class="s">{idr(day["buyVal"])} beli vs {idr(day["sellVal"])} jual</span></div>
<div><span class="l">Sinyal terbukti unggul</span><span class="v">{len(proven)}</span><span class="s">dari {len(I.get("evidence", []))} sinyal yang diuji</span></div>
</div>'''
TODAY = f'''<p class="lead">{E(lead())}</p>{stats}<div class="levels"><div><b>Sinyal beli</b><span>Lolos daftar pantau dan cocok dengan sinyal yang sudah terbukti unggul dari pasar. {'Belum ada saat ini.' if not any(r.get('tier')=='sinyal' for r in I.get('watch', [])) else 'Ada hari ini, ditandai titik hijau.'}</span></div><div><b>Daftar pantau</b><span>Perilaku whale kuat dan posisi harga mendukung, tapi sinyalnya belum terbukti. Pantau, belum beli.</span></div><div><b>Hindari</b><span>HAKI dominan, terutama di sore hari.</span></div></div>
<h2>Daftar pantau</h2><p class="sub">HAKA dominan hari ini, memenuhi minimal 4 dari 6 syarat, tidak pernah ARB minggu ini. Titik = syarat terpenuhi. Kolom kanan: harga penutupan dan perubahan 5 hari. Klik baris untuk rincian.</p>
<div class="legend6"><span>1 HAKA dominan hari ini</span><span>2 Nilai HAKA ≥ Rp 1 M</span><span>3 HAKA dominan ≥ 2 dari 5 hari</span><span>4 Tanpa HAKI dominan 5 hari</span><span>5 Di atas rata-rata 20 hari</span><span>6 Dekat tertinggi 20 hari</span></div>
<div class="list">{watch_rows(I.get("watch", []), "w")}</div>
<h2>Hindari dulu</h2><p class="sub">HAKI dominan hari ini, dan HAKI dominan di sore hari atau 2 hari atau lebih minggu ini.</p>
<div class="list">{watch_rows(I.get("avoid", []), "a")}</div>'''

# ---------- BUKTI ----------
def ev_rows():
    o = []
    for x in I.get('evidence', []):
        a, b = x['d1'], x['d3']
        o.append(f'<tr><td>{E(x["name"])}</td><td class="n">{b["n"] if b else 0}</td><td class="n">{pct(b["beat"], False) if b else "–"}</td>'
                 f'<td class="n {cls(a["ex"]) if a else ""}">{pct(a["ex"]) if a else "–"}</td><td class="n {cls(b["ex"]) if b else ""}">{pct(b["ex"]) if b else "–"}</td>'
                 f'<td><span class="pill {x["tone"]}">{x["verdict"]}</span></td></tr>')
    return ''.join(o)

def entry_rows():
    return ''.join(f'<tr><td>{E(e["g"])}</td><td class="n">{e["n"]}</td><td class="n">{e["up"]}%</td><td class="n">{e["down"]}%</td><td class="n {cls(e["med"])}">{pct(e["med"])}</td><td class="n">{pct(e["high_med"])}</td><td class="n">{e["high2"]}%</td></tr>' for e in I.get('entry', []))

def bullets():
    out = []
    ent = {e['g']: e for e in I.get('entry', [])}
    hk, hi = ent.get('HAKA'), ent.get('HAKI')
    if hk and hi:
        out.append(f"Masuk di harga alert HAKA lalu jual di penutupan besok: naik di {hk['up']}% kasus, turun di {hk['down']}% kasus, median {pct(hk['med'])}. Untuk HAKI: naik {hi['up']}%, turun {hi['down']}%, median {pct(hi['med'])}. HAKA sedikit lebih baik dari HAKI, tapi belum cukup untuk jadi sinyal beli sendiri.")
    hs = ent.get('HAKI sore')
    if hs: out.append(f"Yang paling konsisten adalah sisi hindari: setelah HAKI dominan di sore hari, harga besoknya turun di {hs['down']}% kasus (n={hs['n']}).")
    best = max(I.get('evidence', []), key=lambda x: (x['d3'] or {}).get('t', -9), default=None)
    if best and best['d3']: out.append(f"Sinyal paling menjanjikan sejauh ini: {best['name']}, rata-rata {pct(best['d3']['ex'])} di atas pasar dalam 3 hari, tapi baru {best['d3']['n']} kejadian.")
    b = I.get('base', {}).get('d5')
    if b: out.append(f"Secara umum, saham yang memicu alert whale justru sedikit kalah dari pasar dalam 5 hari ({pct(b['ex'])}). Alert whale menandai saham yang ramai, bukan otomatis saham yang akan naik.")
    return ''.join(f'<li>{E(x)}</li>' for x in out)

def market_chart():
    mk = I.get('market') or []; wd = {w['day']: w for w in D['whaleDay']}
    if not mk: return ''
    W, H, pl, pb = 680, 220, 36, 26; n = len(mk); bw = (W - pl) / n
    mx = max(max(wd.get(m['d'], {}).get('buy', 0), wd.get(m['d'], {}).get('sell', 0)) for m in mk) or 1
    mm = max(abs(m['m']) for m in mk) or 1; mid = (H - pb) / 2
    o = [f'<svg viewBox="0 0 {W} {H}" class="chart" role="img" aria-label="Whale dan pasar per hari">']
    o.append(f'<line x1="{pl}" x2="{W}" y1="{mid:.1f}" y2="{mid:.1f}" class="axis"/>')
    for i, m in enumerate(mk):
        w = wd.get(m['d'], {'buy': 0, 'sell': 0}); x = pl + i * bw
        hb = (mid - 8) * w['buy'] / mx; hs = (mid - 8) * w['sell'] / mx
        o.append(f'<rect x="{x+bw*0.2:.1f}" y="{mid-hb:.1f}" width="{bw*0.28:.1f}" height="{hb:.1f}" class="b"><title>{dl(m["d"])}: {w["buy"]} HAKA</title></rect>')
        o.append(f'<rect x="{x+bw*0.52:.1f}" y="{mid:.1f}" width="{bw*0.28:.1f}" height="{hs:.1f}" class="s"><title>{dl(m["d"])}: {w["sell"]} HAKI</title></rect>')
        o.append(f'<text x="{x+bw/2:.1f}" y="{H-8}" class="tl" text-anchor="middle">{dl(m["d"])}</text>')
    pts = ' '.join(f'{pl+i*bw+bw/2:.1f},{mid - (mid-8)*m["m"]/mm:.1f}' for i, m in enumerate(mk))
    o.append(f'<polyline points="{pts}" class="ln"/>')
    for i, m in enumerate(mk):
        o.append(f'<circle cx="{pl+i*bw+bw/2:.1f}" cy="{mid - (mid-8)*m["m"]/mm:.1f}" r="3" class="pt"><title>{dl(m["d"])}: pasar {pct(m["m"])}</title></circle>')
    o.append('</svg>')
    return ''.join(o) + '<div class="keys"><span><i class="b"></i>HAKA (atas)</span><span><i class="s"></i>HAKI (bawah)</span><span><i class="ln"></i>Median perubahan semua saham</span></div>'

if I['ready']:
    PROOF = f'''<p class="lead">Setiap sinyal diuji: apakah saham yang kena sinyal naik lebih banyak dari median semua saham di hari yang sama. Dengan begitu pasar yang sedang turun tidak membuat semua sinyal terlihat buruk.</p>
<ul class="bul">{bullets()}</ul>
<h2>Sinyal vs pasar</h2><p class="sub">Unggul = persentase kejadian yang naik lebih tinggi dari pasar dalam 3 hari. Selisih = rata-rata kelebihan terhadap pasar. Status "terbukti" butuh minimal 60 kejadian dan hasil yang konsisten.</p>
<div class="scroll"><table><thead><tr><th>Sinyal di hari itu</th><th class="n">Kejadian</th><th class="n">Unggul 3 hari</th><th class="n">Selisih besok</th><th class="n">Selisih 3 hari</th><th>Status</th></tr></thead><tbody>{ev_rows()}</tbody></table></div>
<h2>Kalau beli di harga alert</h2><p class="sub">Beli di harga print whale pertama hari itu, lalu lihat harga besoknya. Gaya BSJP. "Tertinggi besok" = median kenaikan ke harga tertinggi besok; "≥ 2%" = seberapa sering harga tertinggi besok minimal 2% di atas harga beli.</p>
<div class="scroll"><table><thead><tr><th>Dominan</th><th class="n">Kejadian</th><th class="n">Tutup besok naik</th><th class="n">Turun</th><th class="n">Median</th><th class="n">Tertinggi besok</th><th class="n">≥ 2%</th></tr></thead><tbody>{entry_rows()}</tbody></table></div>
<h2>Whale dan pasar per hari</h2>{market_chart()}'''
else:
    PROOF = '<p class="lead">Menunggu harga penutupan dari Mac.</p>'


# ---------- PELACAKAN ----------

BLN3 = ['Jan','Feb','Mar','Apr','Mei','Jun','Jul','Agu','Sep','Okt','Nov','Des']
def month_pager(name, items, unit):
    """items: list of (YYYY-MM-DD, html), newest first. CSS-only month picker: one row per year, 12 cells."""
    if not items: return ''
    by = {}
    for d, h in items: by.setdefault(d[:7], []).append(h)
    ms = sorted(by, reverse=True)
    if len(ms) == 1: return ''.join(by[ms[0]])
    ids = {m: f'{name}{m.replace("-", "")}' for m in ms}
    css = ''.join(f'#{i}:checked~.mps .{i}{{display:block}}#{i}:checked~.mpick label[for={i}]{{background:var(--fg);color:var(--bg);border-color:var(--fg)}}' for i in ids.values())
    radios = ''.join(f'<input type="radio" name="{name}" id="{ids[m]}" class="hid"{" checked" if m == ms[0] else ""}>' for m in ms)
    years = sorted({m[:4] for m in ms}, reverse=True)
    rows = ''
    for y in years:
        cells = ''
        for k in range(1, 13):
            m = f'{y}-{k:02d}'
            cells += f'<label for="{ids[m]}" title="{len(by[m])} {unit}">{BLN3[k-1]}</label>' if m in by else f'<span>{BLN3[k-1]}</span>'
        rows += f'<div class="mrow"><b>{y}</b><div class="mcells">{cells}</div></div>'
    panes = ''.join(f'<div class="mp {ids[m]}"><p class="mhd">{BLN3[int(m[5:])-1]} {m[:4]} · {len(by[m])} {unit}</p>{"".join(by[m])}</div>' for m in ms)
    return f'<style>{css}</style>{radios}<div class="mpick">{rows}</div><div class="mps">{panes}</div>'

RN = I.get('refName') or 'IHSG'
def track_tab():
    if not I.get('track'): return '<p class="empty">Menunggu harga penutupan.</p>'
    TS = I['trackSum']
    def tsrow(h, lab):
        x = TS.get(str(h)) or {}
        if x.get('n', 0) < 3: return f'<tr><td>{lab}</td><td class="n">{x.get("n",0)}</td><td class="n">–</td><td class="n">–</td><td><span class="pill">Data belum cukup</span></td></tr>'
        v = ('Terbukti unggul', 'pos') if x['n'] >= 60 and x['t'] >= 2 else ('Cenderung lebih buruk', 'neg') if x['t'] <= -2 else ('Menjanjikan, belum pasti', 'warn') if x['t'] >= 1.5 else ('Belum terbukti', '')
        return f'<tr><td>{lab}</td><td class="n">{x["n"]}</td><td class="n">{x["beat"]}%</td><td class="n {cls(x["ex"])}">{pct(x["ex"])}</td><td><span class="pill {v[1]}">{v[0]}</span></td></tr>'
    summ = ''.join(tsrow(h, l) for h, l in ((1, 'Besok'), (3, '3 hari'), (5, '5 hari'), (10, '10 hari')))
    by = {}
    for t in I['track']: by.setdefault(t['d'], []).append(t)
    ds = sorted(by, reverse=True)
    hdr = ''.join(f'<th class="n">H{h}</th>' for h in range(1, 11))
    def block(d):
        rows = ''
        for t in by[d]:
            cells = {p['h']: p for p in t['path']}
            td = ''.join(f'<td class="n {cls(cells[h]["r"]) if h in cells else ""}" title="{"vs pasar " + pct(cells[h]["x"]) if h in cells else "belum"}">{pct(cells[h]["r"]) if h in cells else "<span class=\'dim\'>·</span>"}</td>' for h in range(1, 11))
            last = t['path'][-1] if t['path'] else None
            rows += f'<tr><td class="tk">{t["s"]}{" <span class=\"star\">●</span>" if t["tier"]=="sinyal" else ""}</td><td class="n">{num(t["c0"])}</td>{td}<td class="n">{num(last["c"]) if last else "–"}</td><td class="n {cls(last["r"]) if last else ""}"><b>{pct(last["r"]) if last else "–"}</b></td><td class="n">{pct(t["max"]) if t["max"] is not None else "–"}</td><td class="n {cls(last["x"]) if last else ""}">{pct(last["x"]) if last else "–"}</td></tr>'
        left = 10 - max((len(t['path']) for t in by[d]), default=0)
        st_ = 'selesai' if left <= 0 else ('mulai besok' if left == 10 else f'{left} hari lagi')
        lasts = [t['path'][-1]['r'] for t in by[d] if t['path']]
        avg = sum(lasts) / len(lasts) if lasts else None
        rp = (I.get('refPath') or {}).get(d) or []; nmax = max((len(t['path']) for t in by[d]), default=0)
        rv = rp[nmax - 1] if 0 < nmax <= len(rp) else None
        rcell = ''.join(f'<td class="n {cls(rp[h-1])}">{pct(rp[h-1])}</td>' if h <= min(len(rp), nmax) else '<td></td>' for h in range(1, 11))
        rows += f'<tr class="ref"><td>{RN}</td><td></td>{rcell}<td></td><td class="n {cls(rv)}"><b>{pct(rv) if rv is not None else "–"}</b></td><td></td><td></td></tr>'
        up = sum(1 for x in lasts if rv is not None and x > rv)
        return f'<details class="coh"{" open" if d == ds[0] else ""}><summary><span class="dd">{dl(d)}</span><span class="dm">{len(by[d])} saham · {st_}</span><span class="ch"><span class="{cls(avg)}">{"rata-rata " + pct(avg) if avg is not None else "–"}</span>{f' <span class="m">· {RN} {pct(rv)} · {up} dari {len(lasts)} lebih baik</span>' if rv is not None and lasts else ""}</span></summary><div class="scroll"><table class="trk"><thead><tr><th>Saham</th><th class="n">Masuk</th>{hdr}<th class="n">Keluar</th><th class="n">Hasil</th><th class="n">Tertinggi</th><th class="n">vs pasar</th></tr></thead><tbody>{rows}</tbody></table></div></details>'
    body = month_pager('tm', [(d, block(d)) for d in ds], 'daftar')
    nd = len(ds); nfin = sum(1 for d in ds if 10 - max((len(t['path']) for t in by[d]), default=0) <= 0)
    S1 = f"""<h2>Rekam jejak daftar pantau</h2><p class="sub">Semua daftar pantau sejak 30 Nov. Unggul = persentase yang naik lebih tinggi dari median 287 saham. Selisih = rata-rata kelebihan terhadap pasar.</p>
<div class="scroll"><table><thead><tr><th>Jangka</th><th class="n">Saham</th><th class="n">Unggul</th><th class="n">Selisih vs pasar</th><th>Status</th></tr></thead><tbody>{summ}</tbody></table></div>"""
    S2 = exit_tab() or '<p class="empty">Belum cukup data.</p>'
    S3 = f"""<p class="sub">Masuk = harga penutupan hari daftar dibuat. H1 sampai H10 = perubahan dari harga masuk ke penutupan hari ke-n. Keluar dan Hasil = harga penutupan dan perubahan di hari terakhir yang sudah terlacak (H10 kalau sudah selesai). Tertinggi = kenaikan ke harga tertinggi selama dilacak. vs pasar = Hasil dikurangi median perubahan semua saham di periode yang sama; positif berarti lebih baik dari pasar walau harganya sendiri turun. Titik hijau = level Sinyal beli. Baris abu-abu {RN} = pergerakan {RN} di periode yang sama, sebagai konteks: kalau {RN} turun 4% dan sahamnya cuma turun 1%, saham itu tetap melawan arus. Di judul tiap tanggal, “lebih baik” = jumlah saham yang hasilnya di atas {RN}.</p>{body}"""
    subs = [('Rekam jejak', 'Unggul dari pasar atau tidak', S1), ('Kapan keluar', 'Hari dan aturan keluar terbaik', S2), ('Per tanggal', f'{nd} daftar, {nfin} sudah selesai', S3)]
    css = ''.join(f'#st{k}:checked~.subs .sp{k}{{display:block}}#st{k}:checked~.subnav label[for=st{k}]{{border-color:var(--fg);background:var(--card)}}#st{k}:checked~.subnav label[for=st{k}] b{{color:var(--fg)}}' for k in range(len(subs)))
    radios = ''.join(f'<input type="radio" name="st" id="st{k}" class="hid"{" checked" if k == 0 else ""}>' for k in range(len(subs)))
    navs = '<div class="subnav">' + ''.join(f'<label for="st{k}"><b>{t}</b><span>{d}</span></label>' for k, (t, d, _) in enumerate(subs)) + '</div>'
    def nxt(k):
        if k + 1 >= len(subs): return ''
        return f'<label class="next" for="st{k+1}">Lanjut ke {subs[k+1][0]} →</label>'
    panes = '<div class="subs">' + ''.join(f'<div class="sp sp{k}">{b}{nxt(k)}</div>' for k, (_, _, b) in enumerate(subs)) + '</div>'
    return f"""<style>{css}</style><p class="lead">Setiap daftar pantau dilacak 10 hari bursa sejak harga penutupan hari itu. Kalau rekam jejaknya terbukti unggul dari pasar, saham yang lolos 6 dari 6 syarat otomatis naik level jadi Sinyal beli.</p>
{radios}{navs}{panes}"""

def exit_tab():
    H = I.get('hold') or []; RL = I.get('rules') or []
    if not H: return ''
    bx = max(H, key=lambda x: x['x']); ba = max(H, key=lambda x: x['avg'])
    rows = ''.join(f'<tr{" class=hl" if x["h"] in (bx["h"], ba["h"]) else ""}><td>Jual di penutupan H{x["h"]}</td><td class="n">{x["n"]}</td><td class="n">{x["win"]}%</td><td class="n {cls(x["avg"])}">{pct(x["avg"])}</td><td class="n {cls(x["x"])}">{pct(x["x"])}</td></tr>' for x in H)
    rr = ''.join(f'<tr><td>Target +{r["tp"]}% atau stop −{r["sl"]}%</td><td class="n">{r["n"]}</td><td class="n">{r["win"]}%</td><td class="n {cls(r["avg"])}">{pct(r["avg"])}</td><td class="n">{str(r["days"]).replace(".", ",")} hari</td></tr>' for r in RL[:6])
    txt = (f"Sejauh ini hasil terbaik adalah keluar cepat: jual di penutupan H{ba['h']} memberi rata-rata {pct(ba['avg'])}, dan keunggulan terbesar terhadap pasar ada di H{bx['h']} ({pct(bx['x'])}). "
           "Makin lama ditahan, hasil rata-ratanya makin turun, sebagian karena pasar sedang turun.")
    return f"""<p class="sub">{E(txt)} Untung = persentase saham yang hasilnya di atas 0%.</p>
<div class="scroll"><table><thead><tr><th>Cara keluar</th><th class="n">Saham</th><th class="n">Untung</th><th class="n">Rata-rata hasil</th><th class="n">vs pasar</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="sub" style="margin-top:14px">Aturan target dan stop: keluar begitu harga tertinggi harian menyentuh target, atau harga terendah menyentuh stop. Kalau keduanya kena di hari yang sama, dianggap kena stop dulu (perkiraan paling hati-hati). Kalau tidak kena sampai H10, jual di penutupan H10. Hanya daftar pantau yang sudah selesai 10 hari ({RL[0]["n"] if RL else 0} saham).</p>
<div class="scroll"><table><thead><tr><th>Aturan</th><th class="n">Saham</th><th class="n">Untung</th><th class="n">Rata-rata hasil</th><th class="n">Rata-rata ditahan</th></tr></thead><tbody>{rr}</tbody></table></div>"""
TRACK = track_tab()

# ---------- PER SAHAM ----------
def grid():
    if not I.get('grid'): return '<p class="empty">Menunggu harga penutupan.</p>'
    hdr = ''.join(f'<th class="n">{dl(d)}</th>' for d in I['gridDays'])
    rows = []
    for g in I['grid']:
        td = ''
        for c in g['cells']:
            side = 'hb' if c['b'] > c['s'] else 'hs' if c['s'] > c['b'] else ''
            mark = ('▲' * min(c['b'], 3) if c['b'] > c['s'] else '▼' * min(c['s'], 3) if c['s'] > c['b'] else ('•' if c['b'] else ''))
            td += f'<td class="n {side}" title="{c["b"]} HAKA, {c["s"]} HAKI"><span class="mk">{mark}</span><span class="{cls(c["chg"])}">{pct(c["chg"]) if c["chg"] is not None else ""}</span></td>'
        rows.append(f'<tr><td class="tk">{g["s"]}</td>{td}<td class="n {cls(g["tot"])}"><b>{pct(g["tot"])}</b></td></tr>')
    gr = I.get('gridRef') or {}
    if gr.get('cells'):
        rows.insert(0, f'<tr class="ref"><td>{RN}</td>' + ''.join(f'<td class="n {cls(v)}">{pct(v) if v is not None else ""}</td>' for v in gr['cells']) + f'<td class="n {cls(gr.get("tot"))}"><b>{pct(gr["tot"]) if gr.get("tot") is not None else "–"}</b></td></tr>')
    return f'<div class="scroll"><table class="grid"><thead><tr><th>Saham</th>{hdr}<th class="n">10 hari</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
STOCK = f'''<p class="lead">30 saham dengan whale paling sering, {len(I.get("gridDays", []))} hari bursa terakhir. Sel hijau dengan ▲ = HAKA dominan hari itu, sel merah dengan ▼ = HAKI dominan. Jumlah segitiga = jumlah print whale sisi itu (▲▲▲ berarti 3 atau lebih). • = HAKA dan HAKI sama banyak. Arahkan kursor ke sel untuk angka persisnya. Angka di sel = perubahan harga penutupan hari itu dibanding penutupan hari bursa sebelumnya.</p>{grid()}<p class="sub" style="margin-top:10px">Kolom 10 hari = perubahan harga dari penutupan sehari sebelum kolom pertama sampai penutupan hari terakhir. Ini sama dengan gabungan semua angka harian di barisnya, bukan jumlah sinyal. Baris pertama ({RN}) jadi pembanding: saham yang hijau saat {RN} merah berarti melawan arus. Tabel diurutkan dari saham dengan whale paling sering sejak 30 Nov.</p>'''

# ---------- PER HARI ----------
PER = 10
days = [d for d in reversed(D['daily']) if not (d['whale'] == 0 and d['alerts'] < 30)]
mkd = {m['d']: m['m'] for m in I.get('market', [])}
def day_block(d, first):
    tot = d['buy'] + d['sell']; bp = round(100 * d['buy'] / tot) if tot else 50
    lean = 'HAKA dominan' if bp >= 60 else 'HAKI dominan' if bp <= 40 else 'seimbang'
    tops = ''.join(f'<tr><td class="tk">{t["s"]}</td><td class="n">{t["b"]}</td><td class="n">{t["sx"]}</td><td class="n">{idr(t["bv"]) if t["bv"] else "–"}</td><td class="n">{idr(t["sv"]) if t["sv"] else "–"}</td><td class="n {cls(chg(t["s"], d["day"]))}">{pct(chg(t["s"], d["day"]))}</td></tr>' for t in d['top'])
    extra = []
    if d['new']: extra.append(('Baru muncul', ', '.join(d['new'])))
    if d['absBid']: extra.append(('Pembeli besar menahan bid', ', '.join(d['absBid'])))
    if d['absOffer']: extra.append(('Penjual besar menahan offer', ', '.join(d['absOffer'])))
    if d['floor']: extra.append(('Terkunci ARB', ', '.join(d['floor'])))
    ex = ''.join(f'<p class="meta"><b>{k}:</b> {E(v)}</p>' for k, v in extra)
    m = mkd.get(d['day']); rd = (I.get('refDay') or {}).get(d['day'])
    return (f'<details class="day"{" open" if first else ""}><summary><span class="dd">{dl(d["day"])}</span><span class="bar"><i style="width:{bp}%"></i></span>'
            f'<span class="dm">{d["buy"]} HAKA · {d["sell"]} HAKI · {lean}</span><span class="ch {cls(rd)}">{RN + " " + pct(rd) if rd is not None else ""}</span></summary>'
            f'<div class="body"><div class="scroll"><table><thead><tr><th>Saham</th><th class="n">HAKA</th><th class="n">HAKI</th><th class="n">Nilai HAKA</th><th class="n">Nilai HAKI</th><th class="n">Harga</th></tr></thead><tbody>{tops}</tbody></table></div>{ex}</div></details>')
DAYS = month_pager('dm', [(d['day'], day_block(d, i == 0)) for i, d in enumerate(days)], 'hari bursa')
DAILY = f'<p class="lead">Ringkasan tiap hari bursa, terbaru di atas. Batang = porsi HAKA (hijau) vs HAKI.</p>{DAYS}'

# ---------- METODE ----------
K = D['kpi']
METHOD = f'''<ul class="bul">
<li>Sumber: log whale-watcher ({num(K["alerts"])} alert setelah duplikat dibuang, {num(K["dup"])} duplikat) dan harga penutupan harian {I.get("nsym", 0)} saham dari Stockbit, sampai {dl(I["priceLast"]) if I.get("priceLast") else "–"}.</li>
<li>Analisa hanya memakai data sejak 30 Nov, karena ambang whale dinaikkan pada 29 dan 30 Nov. Data sebelumnya tidak sebanding.</li>
<li>HAKA atau HAKI dominan = jumlah print besar sisi itu lebih banyak hari itu. Sore = pukul 14:00 ke atas.</li>
<li>"Pembeli besar menahan bid" = bid terus diisi ulang walau dimakan jual kecil. "Penjual besar menahan offer" = offer terus diisi ulang walau dimakan beli kecil.</li>
<li>Semua hasil dibandingkan dengan median perubahan 287 saham di hari yang sama. Status "terbukti" butuh minimal 60 kejadian dengan hasil konsisten (t ≥ 2). Banyak sinyal diuji sekaligus, jadi satu hasil bagus dengan data sedikit bisa kebetulan.</li>
<li>Catatan data: 8 Des hanya terekam setengah hari. 2 sampai 4 Des sempat ada dua watcher berjalan bersamaan; duplikatnya sudah dibuang.</li>
<li>Pelacakan dihitung ulang setiap hari dari data mentah memakai aturan daftar pantau yang berlaku sekarang, dengan data sampai hari daftar itu dibuat saja (tanpa mengintip masa depan).</li>
<li>Halaman ini alat bantu, bukan saran investasi. Cocokkan dengan chart dan broker summary sebelum masuk.</li>
</ul>'''

TABS = [('today', 'Hari ini', TODAY), ('track', 'Pelacakan', TRACK), ('proof', 'Bukti', PROOF), ('stock', 'Per saham', STOCK), ('daily', 'Per hari', DAILY), ('method', 'Metode', METHOD)]
tcss = ''.join(f'#t-{k}:checked~main .p-{k}{{display:block}}#t-{k}:checked~nav label[for=t-{k}]{{color:var(--fg);border-bottom-color:var(--fg)}}' for k, _, _ in TABS)
radios = ''.join(f'<input type="radio" name="tab" id="t-{k}" class="hid"{" checked" if i == 0 else ""}>' for i, (k, _, _) in enumerate(TABS))
nav = '<nav>' + ''.join(f'<label for="t-{k}">{n}</label>' for k, n, _ in TABS) + '</nav>'
panels = ''.join(f'<section class="p p-{k}">{b}</section>' for k, _, b in TABS)

CSS = '''
:root{color-scheme:light;--bg:#fbfbfa;--card:#fff;--fg:#1a1a1a;--mute:#6b6b6b;--line:#e7e6e3;--soft:#f3f2ef;--pos:#0f7b3e;--neg:#c2362f;--posbg:#e8f4ec;--negbg:#fbeceb;--warn:#a86a00;--warnbg:#fbf3e3}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){color-scheme:dark;--bg:#111;--card:#171717;--fg:#ececec;--mute:#9a9a9a;--line:#2a2a2a;--soft:#1f1f1f;--pos:#3fbf74;--neg:#ef6b62;--posbg:#16271d;--negbg:#2c1a19;--warn:#e0a63a;--warnbg:#2a2215}}
:root[data-theme="dark"]{color-scheme:dark;--bg:#111;--card:#171717;--fg:#ececec;--mute:#9a9a9a;--line:#2a2a2a;--soft:#1f1f1f;--pos:#3fbf74;--neg:#ef6b62;--posbg:#16271d;--negbg:#2c1a19;--warn:#e0a63a;--warnbg:#2a2215}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,Roboto,sans-serif;-webkit-font-smoothing:antialiased}
.wrap{max-width:920px;margin:0 auto;padding:28px 16px 64px}
header h1{font-size:22px;font-weight:600;margin:0;letter-spacing:-.01em}header p{margin:4px 0 0;color:var(--mute);font-size:13px}
.hid{position:absolute;opacity:0;pointer-events:none}
nav{position:sticky;top:0;z-index:5;background:var(--bg);display:flex;gap:22px;border-bottom:1px solid var(--line);margin:20px 0 24px;overflow-x:auto}
nav label{cursor:pointer;padding:12px 0;color:var(--mute);font-size:14px;border-bottom:2px solid transparent;white-space:nowrap}
.p{display:none}
h2{font-size:16px;font-weight:600;margin:32px 0 4px}
.lead{font-size:16px;margin:0 0 18px;max-width:70ch}
.sub{color:var(--mute);font-size:13px;margin:0 0 12px;max-width:75ch}
.empty{color:var(--mute);font-size:14px}
.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:1px;background:var(--line);border:1px solid var(--line);border-radius:10px;overflow:hidden}
.stats>div{background:var(--card);padding:14px 16px;display:flex;flex-direction:column}
.stats .l{font-size:12px;color:var(--mute)}.stats .v{font-size:22px;font-weight:600;font-variant-numeric:tabular-nums}.stats .v small{font-size:12px;font-weight:400;color:var(--mute)}.stats .s{font-size:12px;color:var(--mute)}
.legend6{display:flex;flex-wrap:wrap;gap:4px 14px;font-size:12px;color:var(--mute);margin-bottom:8px}
.list{border:1px solid var(--line);border-radius:10px;background:var(--card);overflow:hidden}
.row{border-top:1px solid var(--line)}.row:first-child{border-top:0}
.row summary,.row.flat{display:grid;grid-template-columns:70px 1fr 44px 72px 64px;align-items:center;gap:10px;padding:11px 14px;cursor:pointer;list-style:none}
.row.flat{grid-template-columns:70px 1fr 72px 64px;cursor:default}
.row summary::-webkit-details-marker,.day summary::-webkit-details-marker{display:none}
.tk{font-weight:600;letter-spacing:.02em}.m{font-size:12px;color:var(--mute)}.px,.ch,.n{text-align:right;font-variant-numeric:tabular-nums}.why{font-size:13px;color:var(--mute)}
.dots{display:flex;gap:5px}.dot{width:9px;height:9px;border-radius:50%;border:1.5px solid var(--line);display:inline-block}.dot.on{background:var(--pos);border-color:var(--pos)}
.row .body,.day .body{padding:0 14px 14px 94px;font-size:14px}.row ul{margin:0;padding-left:18px}.row li.warn{color:var(--warn)}.meta{color:var(--mute);font-size:13px;margin:6px 0 0}
.pos{color:var(--pos)}.neg{color:var(--neg)}
table{width:100%;border-collapse:collapse;font-size:14px}th{font-weight:500;color:var(--mute);font-size:12px;text-align:left;padding:8px 10px;border-bottom:1px solid var(--line)}td{padding:9px 10px;border-bottom:1px solid var(--line)}
.scroll{overflow-x:auto;border:1px solid var(--line);border-radius:10px;background:var(--card)}.scroll tr:last-child td{border-bottom:0}
.pill{font-size:12px;padding:2px 8px;border-radius:999px;white-space:nowrap;background:var(--soft);color:var(--mute)}.pill.pos{background:var(--posbg);color:var(--pos)}.pill.neg{background:var(--negbg);color:var(--neg)}.pill.warn{background:var(--warnbg);color:var(--warn)}
.bul{padding-left:18px;margin:0;max-width:75ch}.bul li{margin:8px 0}
.chart{width:100%;height:auto;margin-top:8px}.chart .axis{stroke:var(--line)}.chart .b{fill:var(--pos);opacity:.75}.chart .s{fill:var(--neg);opacity:.75}.chart .ln{fill:none;stroke:var(--fg);stroke-width:1.5}.chart .pt{fill:var(--fg)}.chart .tl{font-size:10px;fill:var(--mute)}
.keys{display:flex;gap:16px;font-size:12px;color:var(--mute);margin-top:4px}.keys i{display:inline-block;width:10px;height:10px;margin-right:5px;vertical-align:-1px;border-radius:2px}.keys i.b{background:var(--pos)}.keys i.s{background:var(--neg)}.keys i.ln{height:2px;background:var(--fg);vertical-align:3px}
.grid td,.grid th{padding:7px 6px;font-size:12px;white-space:nowrap}.grid td.hb{background:var(--posbg)}.grid td.hs{background:var(--negbg)}.grid .mk{display:block;font-size:9px;letter-spacing:-1px;color:var(--mute)}
.day{border-bottom:1px solid var(--line)}.day summary{display:grid;grid-template-columns:64px 90px 1fr auto;gap:12px;align-items:center;padding:12px 0;cursor:pointer;list-style:none}
.dd{font-weight:600}.dm{font-size:13px;color:var(--mute)}.bar{height:6px;background:var(--negbg);border-radius:3px;overflow:hidden}.bar i{display:block;height:100%;background:var(--pos)}
.day .body{padding:0 0 14px}
tr.hl td{background:var(--soft);font-weight:600}
.levels{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:18px 0 4px}.levels>div{border:1px solid var(--line);border-radius:10px;padding:10px 12px;background:var(--card);font-size:13px}.levels b{display:block;font-size:14px;margin-bottom:2px}.levels span{color:var(--mute)}.levels>div:first-child{border-color:var(--pos)}
.star{color:var(--pos);font-size:10px;vertical-align:2px}h3{font-size:14px;font-weight:600;margin:22px 0 8px}h3 .m{font-weight:400;color:var(--mute)}.trk td,.trk th{padding:7px 6px;font-size:12px;white-space:nowrap}.dim{color:var(--line)}
.subnav{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:4px 0 20px}.subnav label{cursor:pointer;border:1px solid var(--line);border-radius:10px;padding:10px 12px;background:var(--soft)}.subnav b{display:block;font-size:14px;font-weight:600;color:var(--mute)}.subnav span{display:block;font-size:12px;color:var(--mute)}.sp{display:none}.sp h2:first-child{margin-top:0}.next{display:inline-block;margin-top:20px;cursor:pointer;font-size:14px;color:var(--fg);border-bottom:1px solid var(--line)}
.mpick{border:1px solid var(--line);border-radius:10px;background:var(--card);padding:8px 12px;margin-bottom:14px}.mrow{display:flex;align-items:center;gap:12px;padding:4px 0}.mrow>b{font-size:13px;width:38px;color:var(--mute);font-weight:500}.mcells{display:grid;grid-template-columns:repeat(12,1fr);gap:4px;flex:1}.mcells label,.mcells span{text-align:center;font-size:12px;padding:4px 0;border-radius:6px;border:1px solid transparent}.mcells label{cursor:pointer;border-color:var(--line);color:var(--fg)}.mcells span{color:var(--line)}.mp{display:none}.mhd{font-size:13px;color:var(--mute);margin:0 0 6px}
.coh{border-bottom:1px solid var(--line)}.coh summary{display:grid;grid-template-columns:70px 1fr auto;gap:12px;align-items:center;padding:12px 0;cursor:pointer;list-style:none}.coh summary::-webkit-details-marker{display:none}.coh .scroll{margin-bottom:14px}
tr.ref td{background:var(--soft);color:var(--mute);font-size:12px}tr.ref td:first-child{font-weight:600}
.pgnav{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:8px}.pgnav label{cursor:pointer;font-size:13px;padding:4px 10px;border:1px solid var(--line);border-radius:6px;color:var(--mute)}.pg{display:none}
@media (max-width:640px){.levels{grid-template-columns:1fr}.subnav label span{display:none}.mcells{grid-template-columns:repeat(6,1fr)}.row summary{grid-template-columns:56px 1fr 60px 58px}.row summary .m{display:none}.row .body{padding-left:14px}.day summary{grid-template-columns:56px 1fr auto}.day summary .bar{display:none}}
'''
page = f'''<!DOCTYPE html><html lang="id"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Whale Watcher</title>
<style>{CSS}{tcss}</style></head><body><div class="wrap">
<header><h1>Whale Watcher</h1><p>Alert sampai {dl(D["kpi"]["last"])} · harga penutupan sampai {dl(I["priceLast"]) if I.get("priceLast") else "belum ada"} · {I.get("ndays", 0)} hari bursa dianalisa</p></header>
{radios}{nav}<main>{panels}</main></div></body></html>'''
open(OUT, 'w').write(page)
