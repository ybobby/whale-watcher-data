import json,sys,html
D=json.load(open(sys.argv[1]));K=D['kpi']
def idr(v):
    a=abs(v); s='-' if v<0 else ''
    if a>=1e12: return f"{s}Rp {a/1e12:.2f} T".replace('.',',')
    if a>=1e9: return f"{s}Rp {a/1e9:.1f} M".replace('.',',')
    return f"{s}Rp {a/1e6:.0f} jt"
def n(x): return f"{x:,}".replace(',','.')
def dlab(d): 
    m={'11':'Nov','12':'Des'}; return f"{int(d[8:])} {m[d[5:7]]}"
E=html.escape
# stacked vertical bars

WIN=30
def paginate(name,items,labels,per=10,plabs=None):
    if len(items)<=per and not plabs: return ''.join(items)
    if plabs and len(items)<=1: return ''.join(items)
    pages=[items[i:i+per] for i in range(0,len(items),per)]
    labs=[labels[i:i+per] for i in range(0,len(labels),per)]
    css=''.join(f'#{name}{k}:checked~.pgs .{name}{k}{{display:block}}#{name}{k}:checked~.pgnav label[for={name}{k}]{{background:var(--accent);border-color:var(--accent);color:#fff}}' for k in range(len(pages)))
    o=[f'<style>{css}</style>']+[f'<input type="radio" name="{name}" id="{name}{k}" class="tabin"{" checked" if k==0 else ""}>' for k in range(len(pages))]
    o.append('<div class="pgnav">'+''.join(f'<label for="{name}{k}">{(plabs[k] if plabs else l[0]+" – "+l[-1])}</label>' for k,l in enumerate(labs))+'</div><div class="pgs">')
    o+= [f'<div class="pg {name}{k}">'+''.join(p)+'</div>' for k,p in enumerate(pages)]
    return ''.join(o)+'</div>'
def stacked(rows,keys,cols,labels,w=640,h=240,notes={}):
    pl,pr,pt,pb=36,8,12,40; W=w-pl-pr;H=h-pt-pb
    mx=max(sum(r[k] for k in keys) for r in rows) or 1
    step=10**len(str(int(mx)))//10 or 1
    while mx/step>5: step*=2
    top=((int(mx)//step)+1)*step
    bw=W/len(rows); o=[f'<svg viewBox="0 0 {w} {h}" role="img" class="chart">']
    for t in range(0,top+1,step):
        y=pt+H-H*t/top; o.append(f'<line x1="{pl}" x2="{w-pr}" y1="{y:.1f}" y2="{y:.1f}" class="grid"/><text x="{pl-6}" y="{y+4:.1f}" class="ax" text-anchor="end">{t}</text>')
    for i,r in enumerate(rows):
        x=pl+i*bw+bw*0.18; bwi=bw*0.64; y0=pt+H; tot=sum(r[k] for k in keys)
        segs=[(k,r[k]) for k in keys if r[k]>0]
        for j,(k,v) in enumerate(segs):
            hh=H*v/top; y=y0-hh
            g=2 if j<len(segs)-1 else 0
            rx=4 if j==len(segs)-1 else 0
            o.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bwi:.1f}" height="{max(hh-g,0.5):.1f}" fill="var({cols[k]})" rx="{rx}"><title>{dlab(r["day"])} · {labels[k]}: {v}</title></rect>')
            if rx: o.append(f'<rect x="{x:.1f}" y="{y+4:.1f}" width="{bwi:.1f}" height="{max(hh-4-g,0):.1f}" fill="var({cols[k]})"><title>{dlab(r["day"])} · {labels[k]}: {v}</title></rect>')
            y0=y
        o.append(f'<text x="{x+bwi/2:.1f}" y="{y0-4:.1f}" class="vl" text-anchor="middle">{tot}</text>')
        o.append(f'<text x="{x+bwi/2:.1f}" y="{h-pb+16}" class="ax" text-anchor="middle">{dlab(r["day"])}</text>')
        if r['day'] in notes: o.append(f'<text x="{x+bwi/2:.1f}" y="{h-pb+31}" class="note" text-anchor="middle">{notes[r["day"]]}</text>')
    o.append(f'<line x1="{pl}" x2="{w-pr}" y1="{pt+H}" y2="{pt+H}" class="base"/></svg>')
    return ''.join(o)
def legend(keys,cols,labels): return '<div class="legend">'+''.join(f'<span><i style="background:var({cols[k]})"></i>{labels[k]}</span>' for k in keys)+'</div>'
# whale per day
wc={'buy':'--buy','sell':'--sell','two':'--neutral'}; wl={'buy':'HAKA (beli agresif)','sell':'HAKI (jual agresif)','two':'Dua arah'}
whaleChart=stacked(D['whaleDay'][-WIN:],['buy','sell','two'],wc,wl,notes={'2026-11-30':'ambang final'})
# per day all kinds folded
rows=[]
for r in D['perDay']:
    rows.append({'day':r['day'],'whale':r['whale'],'absorption':r['absorption'],'book-imbalance':r['book-imbalance'],'wall-change':r['wall-change'],'other':r['band-approach']+r['floor-locked']+r['value-surge']})
kk=['whale','absorption','book-imbalance','wall-change','other']
kc={k:f'--s{i+1}' for i,k in enumerate(kk)}
kl={'whale':'🐋 Whale','absorption':'🧽 Antrean terserap','book-imbalance':'📚 Book imbalance','wall-change':'🧱 Wall change','other':'Lainnya (ARA/ARB, ARB lock, value surge)'}
kindChart=stacked(rows[-WIN:],kk,kc,kl,h=260)
# hours
hrs=D['hours'];w,h=640,200;pl,pb,pt=36,28,14;W=w-pl-8;H=h-pt-pb;mx=max(v for _,v in hrs);bw=W/len(hrs)
o=[f'<svg viewBox="0 0 {w} {h}" class="chart" role="img">']
for t in range(0,mx+1,50):
    y=pt+H-H*t/(mx*1.08); o.append(f'<line x1="{pl}" x2="{w-8}" y1="{y:.1f}" y2="{y:.1f}" class="grid"/><text x="{pl-6}" y="{y+4:.1f}" class="ax" text-anchor="end">{t}</text>')
for i,(lab,v) in enumerate(hrs):
    hh=H*v/(mx*1.08);x=pl+i*bw+bw*.2;bwi=bw*.6;y=pt+H-hh
    o.append(f'<path d="M{x:.1f},{pt+H} V{y+4:.1f} q0,-4 4,-4 h{bwi-8:.1f} q4,0 4,4 V{pt+H} Z" fill="var(--s1)"><title>{lab}–{lab[:3]}{"30" if lab.endswith("00") else "59"} WIB: {v} whale</title></path>')
    o.append(f'<text x="{x+bwi/2:.1f}" y="{y-4:.1f}" class="vl" text-anchor="middle">{v}</text><text x="{x+bwi/2:.1f}" y="{h-10}" class="ax" text-anchor="middle">{lab}</text>')
o.append(f'<line x1="{pl}" x2="{w-8}" y1="{pt+H}" y2="{pt+H}" class="base"/></svg>');hourChart=''.join(o)
# top whale horizontal
tw=D['topWhale'];w=640;rh=26;pl=60;h=rh*len(tw)+10;mxn=max(r['n'] for r in tw);W=250
o=[f'<svg viewBox="0 0 {w} {h}" class="chart" role="img"><text x="{pl+W+60}" y="10" class="axh">Nilai HAKA</text><text x="{pl+W+170}" y="10" class="axh">Nilai HAKI</text><text x="{w-4}" y="10" class="axh" text-anchor="end">Selisih</text>']
for i,r in enumerate(tw):
    y=14+i*rh;x=pl;wb=W*r['nb']/mxn;ws=W*r['ns']/mxn;wt=W*(r['n']-r['nb']-r['ns'])/mxn
    o.append(f'<text x="{pl-8}" y="{y+13}" class="lab" text-anchor="end">{r["s"]}</text>')
    for wd,c,lab,v in [(wb,'--buy','HAKA',r['nb']),(ws,'--sell','HAKI',r['ns']),(wt,'--neutral','dua arah',r['n']-r['nb']-r['ns'])]:
        if wd>0: o.append(f'<rect x="{x:.1f}" y="{y+3}" width="{max(wd-2,1):.1f}" height="14" rx="2" fill="var({c})"><title>{r["s"]} · {lab}: {v} alert</title></rect>');x+=wd
    o.append(f'<text x="{x+4:.1f}" y="{y+14}" class="vl">{r["n"]}</text>')
    net=r['buy']-r['sell']
    o.append(f'<text x="{pl+W+60}" y="{y+14}" class="vs">{idr(r["buy"])}</text><text x="{pl+W+170}" y="{y+14}" class="vs">{idr(r["sell"])}</text><text x="{w-4}" y="{y+14}" class="vs b" text-anchor="end">{"▲ " if net>0 else "▼ "}{idr(abs(net))}</text>')
o.append('</svg>');topChart=''.join(o)
# diverging net
def diverge(items,side):
    w=310;rh=24;h=rh*len(items)+4;pl=52;mx=max(abs(r['net']) for r in D['netBuy']+D['netSell']);W=w-pl-80
    o=[f'<svg viewBox="0 0 {w} {h}" class="chart" role="img">']
    for i,r in enumerate(items):
        y=i*rh;wd=W*abs(r['net'])/mx
        o.append(f'<text x="{pl-8}" y="{y+15}" class="lab" text-anchor="end">{r["s"]}</text><rect x="{pl}" y="{y+4}" width="{max(wd,1):.1f}" height="14" rx="3" fill="var({"--buy" if side=="b" else "--sell"})"><title>{r["s"]}: selisih {idr(r["net"])} dari {r["n"]} alert whale</title></rect><text x="{pl+wd+5:.1f}" y="{y+15}" class="vs">{idr(abs(r["net"]))}</text>')
    o.append('</svg>');return ''.join(o)
# absorption
ab=D['absorb'];w=640;rh=24;pl=60;h=rh*len(ab)+6;mx=max(r['offer']+r['bid'] for r in ab);W=330
o=[f'<svg viewBox="0 0 {w} {h}" class="chart" role="img">']
for i,r in enumerate(ab):
    y=i*rh;wo=W*r['offer']/mx;wb=W*r['bid']/mx
    o.append(f'<text x="{pl-8}" y="{y+15}" class="lab" text-anchor="end">{r["s"]}</text>')
    o.append(f'<rect x="{pl}" y="{y+4}" width="{max(wo-2,1):.1f}" height="14" rx="2" fill="var(--sell)"><title>{r["s"]} · tembok jual menyerap beli kecil: {r["offer"]}x</title></rect>')
    if wb: o.append(f'<rect x="{pl+wo:.1f}" y="{y+4}" width="{max(wb-2,1):.1f}" height="14" rx="2" fill="var(--buy)"><title>{r["s"]} · antrean beli menyerap jual kecil: {r["bid"]}x</title></rect>')
    o.append(f'<text x="{pl+wo+wb+4:.1f}" y="{y+15}" class="vl">{r["offer"]} / {r["bid"]}</text><text x="{w-4}" y="{y+15}" class="vs" text-anchor="end">{idr(r["val"])} terserap</text>')
o.append('</svg>');absChart=''.join(o)
absDay=stacked(D['absDay'][max(4,len(D['absDay'])-WIN):],['offer','bid'],{'offer':'--sell','bid':'--buy'},{'offer':'Tembok jual menyerap beli kecil','bid':'Antrean beli menyerap jual kecil'},h=200)
fl=''.join(f'<li><b>{E(s)}</b><span>{c}x</span></li>' for s,c in D['floor'])
bp=round(100*K['buy']/K['whale'])
_tr=[f'<tr><td>{dlab(p["day"])}</td><td>{p["whale"]}</td><td>{w["buy"]}</td><td>{w["sell"]}</td><td>{p["absorption"]}</td><td>{p["book-imbalance"]}</td><td>{p["wall-change"]}</td><td>{p["band-approach"]+p["floor-locked"]+p["value-surge"]}</td></tr>' for p,w in zip(D['perDay'],D['whaleDay'])][::-1]
_tl=[dlab(p['day']) for p in D['perDay']][::-1]
TROWS=_tr;TLABS=_tl;trs=''
REPX={'KPI_ALERTS':n(K['alerts']),'KPI_SENT':n(K['sent']),'KPI_LOG':n(K['logonly']),'KPI_WHALE':n(K['whale']),'KPI_BUY':n(K['buy']),'KPI_SELL':n(K['sell']),'KPI_TWO':n(K['two']),
'KPI_BUYVAL':idr(K['buyVal']),'KPI_SELLVAL':idr(K['sellVal']),'KPI_SYM':n(K['symbols']),'KPI_WSYM':n(K['whaleSymbols']),'KPI_FOL':n(K['follow']),'KPI_BP':str(bp),'KPI_SP':str(100-bp),
'LAST_AT':K['lastAt'],'ABS_OFFER':str(D['absTot']['offer']),'ABS_BID':str(D['absTot']['bid']),
'C_WHALE':whaleChart,'L_WHALE':legend(['buy','sell','two'],wc,wl),'C_KIND':kindChart,'L_KIND':legend(kk,kc,kl),'C_HOUR':hourChart,'C_TOP':topChart,'L_TOP':legend(['buy','sell','two'],wc,wl),
'C_NETB':diverge(D['netBuy'],'b'),'C_NETS':diverge(D['netSell'],'s'),'C_ABS':absChart,'C_ABSDAY':absDay,'L_ABS':legend(['offer','bid'],{'offer':'--sell','bid':'--buy'},{'offer':'Tembok jual menyerap beli kecil','bid':'Antrean beli menyerap jual kecil'}),
'FLOOR':fl,'ROWS':trs,'KPI_DUP':n(K['dup']),'PASSES':n(D['passes']),'PFAIL':n(D['passFail'])}

tpl=open(sys.argv[2]).read()
wdays=[w for w in D['whaleDay'] if w['day']>='2026-11-30']
hb=[dlab(w['day']) for w in wdays if w['buy']>w['sell']]; hs=[dlab(w['day']) for w in wdays if w['sell']>w['buy']]
I_WHALE=("Angka 26–27 Nov tinggi karena ambang whale masih rendah; bandingkan mulai 30 Nov. Sejak itu HAKA unggul pada "+", ".join(hb)+" dan HAKI unggul pada "+(", ".join(hs) or "tidak ada hari")+".")
tot=sum(v for _,v in D['hours']) or 1; late=sum(v for k,v in D['hours'] if k>='14:00'); pk=max(D['hours'],key=lambda x:x[1])
I_HOUR=f"Dua jam terakhir (14:00–16:00) memuat {round(100*late/tot)}% whale. Slot tersibuk {pk[0]} WIB dengan {pk[1]} whale."
t=D['topWhale']; lean=lambda r:'HAKA' if r['nb']>r['ns'] else 'HAKI' if r['ns']>r['nb'] else 'seimbang'
hk=[r['s'] for r in t if r['nb']>=3*max(r['ns'],1)][:3]; hi=[r['s'] for r in t if r['ns']>=2*max(r['nb'],1)][:3]
I_TOP=f"{t[0]['s']} paling sering muncul ({t[0]['n']} alert, HAKA {t[0]['nb']} lawan HAKI {t[0]['ns']}). "+(("Hampir seluruhnya HAKA: "+", ".join(hk)+". ") if hk else "")+(("Condong HAKI: "+", ".join(hi)+".") if hi else "")
a=D['absorb'][0]
I_ABS=f"Tembok jual diserap beli kecil {D['absTot']['offer']} kali, antrean beli diserap jual kecil {D['absTot']['bid']} kali. {a['s']} paling sering ({a['offer']} tembok jual, {a['bid']} antrean beli)."
REPX.update({'RANGE':dlab(K['first'])+' – '+dlab(K['last'])+' '+K['last'][:4],'DAYS':str(K['days']),'I_WHALE':I_WHALE,'I_HOUR':I_HOUR,'I_TOP':I_TOP,'I_ABS':I_ABS})
# ---------- kesimpulan, streak, studi, harian ----------
def pct(v): return '–' if v is None else f"{v}%"
def sgn(v): return '–' if v is None else f"{v:+.1f}%".replace('.',',')
recent=[w for w in D['whaleDay'] if w['day']>='2026-11-30']
last5=recent[-5:]; prev=recent[:-5]
def share(ws):
    b=sum(w['buy'] for w in ws); s=sum(w['sell'] for w in ws); return (round(100*b/(b+s)) if b+s else None), b, s
c=[]
sh5,b5,s5=share(last5); shp,_,_=share(prev)
if sh5 is not None:
    trend='' if shp is None else (' Naik dari '+str(shp)+'% di periode sebelumnya.' if sh5>shp+3 else ' Turun dari '+str(shp)+'% di periode sebelumnya.' if sh5<shp-3 else ' Mirip periode sebelumnya ('+str(shp)+'%).')
    c.append(f"5 hari bursa terakhir: HAKA {b5} lawan HAKI {s5}, porsi beli agresif {sh5}%.{trend}")
hk=[r for r in D['streaks'] if r['dir']=='HAKA'][:6]; hi=[r for r in D['streaks'] if r['dir']=='HAKI'][:6]
if hk: c.append("HAKA beruntun sampai hari terakhir: "+", ".join(f"{r['s']} ({r['n']} hari)" for r in hk)+".")
if hi: c.append("HAKI beruntun sampai hari terakhir: "+", ".join(f"{r['s']} ({r['n']} hari)" for r in hi)+".")
c.append(I_HOUR)
c.append(f"Antrean terserap condong ke tembok jual ({D['absTot']['offer']} vs {D['absTot']['bid']}), artinya lebih sering ada penjual besar yang menahan harga daripada pembeli besar.")
c+=D.get('studyConc',[])
CONC=''.join(f'<li>{E(x)}</li>' for x in c)
STREAK=''.join(f'<span class="chip {"cb" if r["dir"]=="HAKA" else "cs"}"><b>{r["s"]}</b> {r["dir"]} {r["n"]}h</span>' for r in D['streaks'][:30]) or '<span class="muted">Belum ada saham dengan sinyal beruntun.</span>'
if D.get('study'):
    rows=''.join(f'<tr class="{"base" if r["group"].startswith("Pembanding") else ""}"><td>{E(r["group"])}</td><td>{r["d3_n"]}</td><td>{pct(r["d1_up"])}</td><td>{pct(r["d3_up"])}</td><td>{pct(r["d5_up"])}</td><td>{sgn(r["d3_med"])}</td><td>{pct(r["bo_pct"])}</td></tr>' for r in D['study'])
    base=[r for r in D['study'] if r['group'].startswith('Pembanding')][0]
    # bar chart % naik D+3
    rs=[r for r in D['study'] if r['d3_up'] is not None]
    w=640;rh=26;pl=230;h=rh*len(rs)+20;W=w-pl-60
    o=[f'<svg viewBox="0 0 {w} {h}" class="chart" role="img">']
    bx=pl+W*base['d3_up']/100
    for i,r in enumerate(rs):
        y=i*rh; wd=W*r['d3_up']/100; col='--neutral' if r['group'].startswith('Pembanding') else '--buy' if ('HAKA' in r['group'] or 'bid' in r['group']) else '--sell'
        o.append(f'<text x="{pl-8}" y="{y+16}" class="lab" text-anchor="end">{E(r["group"])}</text><rect x="{pl}" y="{y+5}" width="{max(wd,1):.1f}" height="14" rx="3" fill="var({col})"><title>{E(r["group"])}: {r["d3_up"]}% naik dalam 3 hari, n={r["d3_n"]}</title></rect><text x="{pl+wd+5:.1f}" y="{y+16}" class="vs">{r["d3_up"]}% · n={r["d3_n"]}</text>')
    o.append(f'<line x1="{bx:.1f}" x2="{bx:.1f}" y1="0" y2="{h-14}" stroke="var(--text-secondary)" stroke-dasharray="3 3"/><text x="{bx:.1f}" y="{h-2}" class="ax" text-anchor="middle">hari biasa {base["d3_up"]}%</text></svg>')
    STUDY=f'<div class="scroll"><div style="min-width:560px">{"".join(o)}</div></div><div class="scroll"><table><thead><tr><th>Sinyal</th><th>n</th><th>Naik D+1</th><th>Naik D+3</th><th>Naik D+5</th><th>Median D+3</th><th>Breakout 5h</th></tr></thead><tbody>{rows}</tbody></table></div><p class="sub" style="margin-top:8px">Harga sampai {D.get("pricesLast")} untuk {D.get("priceSymbols")} saham. Hanya sinyal sejak 30 Nov (ambang final). n = jumlah kejadian yang sudah punya data 3 hari sesudahnya.</p>'
else:
    STUDY='<p class="empty">Data harga harian belum masuk. Begitu skrip harga di Mac berjalan, bagian ini otomatis terisi: berapa persen saham naik 1, 3 dan 5 hari setelah HAKA 1, 2 dan 3 hari beruntun, HAKI, dan antrean terserap, dibanding hari biasa, plus peluang breakout.</p>'
DAYS_HTML=[]
for i,d in enumerate(reversed(D['daily'])):
    if d['whale']==0 and d['alerts']<30: continue
    tot=d['buy']+d['sell']; bp=round(100*d['buy']/tot) if tot else 0
    lean='didominasi HAKA' if bp>=60 else 'didominasi HAKI' if bp<=40 else 'seimbang'
    s1=f"{d['whale']} whale, {lean} ({d['buy']} HAKA, {d['sell']} HAKI)."
    if d['peakHour'] is not None: s1+=f" Paling ramai sekitar pukul {d['peakHour']:02d}:00."
    if d['newCount']: s1+=f" {d['newCount']} saham baru pertama kali muncul."
    tops=''.join(f"<tr><td><b>{E(t['s'])}</b></td><td>{t['b']}</td><td>{t['sx']}</td><td>{idr(t['bv'])}</td><td>{idr(t['sv'])}</td></tr>" for t in d['top'])
    extra=[]
    if d['new']: extra.append('<b>Baru muncul:</b> '+', '.join(d['new'])+(' …' if d['newCount']>len(d['new']) else ''))
    if d['absBid']: extra.append('<b>🧽 Antrean beli menahan:</b> '+', '.join(d['absBid']))
    if d['absOffer']: extra.append('<b>🧽 Tembok jual menahan:</b> '+', '.join(d['absOffer']))
    if d['ara']: extra.append('<b>📏 Mendekati ARA:</b> '+', '.join(d['ara']))
    if d['floor']: extra.append('<b>⛔ Terkunci ARB:</b> '+', '.join(d['floor']))
    DAYS_HTML.append(f'<details {"open" if i==0 else ""}><summary><span class="dd">{dlab(d["day"])}</span><span class="ds">🐋 {d["whale"]} · <span class="tb">{d["buy"]} HAKA</span> / <span class="ts">{d["sell"]} HAKI</span></span><span class="dbar"><i style="width:{bp}%;background:var(--buy)"></i><i style="width:{100-bp}%;background:var(--sell)"></i></span></summary><div class="dbody"><p>{E(s1)}</p>'+(f'<div class="scroll"><table><thead><tr><th>Saham</th><th>HAKA</th><th>HAKI</th><th>Nilai HAKA</th><th>Nilai HAKI</th></tr></thead><tbody>{tops}</tbody></table></div>' if d['top'] else '')+''.join(f'<p class="x">{x}</p>' for x in extra)+'</div></details>')
_dl=[dlab(d['day']) for d in reversed(D['daily']) if not (d['whale']==0 and d['alerts']<30)]
TH='<thead><tr><th>Tanggal</th><th>Whale</th><th>HAKA</th><th>HAKI</th><th>🧽 Serap</th><th>📚 Book</th><th>🧱 Wall</th><th>Lainnya</th></tr></thead>'
_tp=[f'<div class="scroll"><table>{TH}<tbody>{"".join(TROWS[i:i+10])}</tbody></table></div>' for i in range(0,len(TROWS),10)]
_tpl=[f'{TLABS[i]}|{TLABS[min(i+9,len(TLABS)-1)]}' for i in range(0,len(TROWS),10)]
TBL=paginate('pt',_tp,_tp,per=1,plabs=[l.replace('|',' – ') for l in _tpl])
REPX.update({'CONC':CONC,'STREAK':STREAK,'STUDY':STUDY,'DAILY':paginate('pd',DAYS_HTML,_dl),'TABLE':TBL})

# ---------- insight HAKA/HAKI vs harga ----------
PX=D['proxy']; S=PX['stats']
def f1(v): return f"{v:+.1f}%".replace('.',',')
ins=[]
hs,ks=S.get('HAKA|same'),S.get('HAKI|same'); hn,kn=S.get('HAKA|next'),S.get('HAKI|next')
if hs and ks:
    ins.append(f"Di hari yang sama, HAKI lebih 'jujur' daripada HAKA. Saat HAKI dominan, harga turun di {ks['down']}% kasus (median {f1(ks['med'])}). Saat HAKA dominan, harga naik hanya di {hs['up']}% kasus dan turun di {hs['down']}%, jadi beli agresif sering belum langsung mengangkat harga hari itu.")
if hn and kn:
    ins.append(f"Efeknya baru terasa besoknya. Sehari setelah HAKA dominan, harga naik di {hn['up']}% kasus (median {f1(hn['med'])}, n={hn['n']}). Sehari setelah HAKI dominan, harga turun di {kn['down']}% kasus dan naik {kn['up']}% (median {f1(kn['med'])}, n={kn['n']}).")
div_b=[g for g in PX['grid'] if g['b']>=2*max(g['sx'],1) and g['tot'] is not None and g['tot']<0]
div_s=[g for g in PX['grid'] if g['sx']>=2*max(g['b'],1) and g['tot'] is not None and g['tot']>0]
ok_b=[g for g in PX['grid'] if g['b']>=2*max(g['sx'],1) and g['tot'] is not None and g['tot']>0]
ok_s=[g for g in PX['grid'] if g['sx']>=2*max(g['b'],1) and g['tot'] is not None and g['tot']<0]
if div_b: ins.append("HAKA dominan tapi harga malah turun sejak 30 Nov: "+", ".join(f"{g['s']} ({g['b']} HAKA vs {g['sx']} HAKI, {f1(g['tot'])})" for g in sorted(div_b,key=lambda g:g['tot']))+". Pola ini patut dicurigai sebagai beli agresif yang terus diserap penjual besar.")
if ok_b: ins.append("HAKA dominan dan harga ikut naik: "+", ".join(f"{g['s']} ({f1(g['tot'])})" for g in sorted(ok_b,key=lambda g:-g['tot']))+".")
if ok_s: ins.append("HAKI dominan dan harga ikut turun: "+", ".join(f"{g['s']} ({f1(g['tot'])})" for g in sorted(ok_s,key=lambda g:g['tot']))+".")
if div_s: ins.append("HAKI dominan tapi harga naik: "+", ".join(f"{g['s']} ({f1(g['tot'])})" for g in div_s)+".")
INS=''.join(f'<li>{E(x)}</li>' for x in ins)
def scard(t,s,good):
    if not s: return ''
    return f'<div class="kpi"><div class="l">{t}</div><div class="v" style="font-size:24px;color:var({good})">{s["up" if good=="--buy" else "down"]}%</div><div class="s">{"naik" if good=="--buy" else "turun"} · median {f1(s["med"])} · n={s["n"]}</div></div>'
SCARDS=scard('HAKA dominan, harga hari itu',hs,'--buy')+scard('HAKA dominan, harga besoknya',hn,'--buy')+scard('HAKI dominan, harga hari itu',ks,'--sell')+scard('HAKI dominan, harga besoknya',kn,'--sell')
dd=PX['days'][-10:]
hdr=''.join(f'<th>{dlab(d)}</th>' for d in dd)
rws=[]
for g in PX['grid']:
    cs=[c for c in g['cells'] if c['d'] in dd]
    td=''
    for c in cs:
        cl='hb' if c['b']>c['s'] else 'hs' if c['s']>c['b'] else ''
        tag=(f"{c['b']}H" if c['b'] else '')+(' ' if c['b'] and c['s'] else '')+(f"{c['s']}K" if c['s'] else '')
        ch='' if c['chg'] is None else f"<span class=\"{'up' if c['chg']>0 else 'dn' if c['chg']<0 else ''}\">{f1(c['chg'])}</span>"
        td+=f'<td class="{cl}"><b>{tag}</b>{ch}</td>' if (tag or ch) else '<td class="na">·</td>'
    tot='' if g['tot'] is None else f"<span class=\"{'up' if g['tot']>0 else 'dn'}\">{f1(g['tot'])}</span>"
    rws.append(f"<tr><td><b>{g['s']}</b></td>{td}<td>{tot}</td></tr>")
GRID=f'<div class="scroll"><table class="grid"><thead><tr><th>Saham</th>{hdr}<th>Total</th></tr></thead><tbody>{"".join(rws)}</tbody></table></div>'
REPX.update({'INS':INS,'SCARDS':SCARDS,'GRID':GRID,'GRID_N':str(len(dd))})

# ---------- kandidat ----------
SC=D['score']
def pc(s): return '–' if not s else f"{s['up']}%"
def edge_txt(e): return ('+' if e>0 else '')+f"{e:.0f}".replace('.',',')
if SC['top']:
    t0=SC['top'][0]
    HEAD=f"<b>{t0['s']}</b> paling kuat sinyal whale-nya per {dlab(SC['day'])}: "+', '.join(t0['why'][:3])+'.'
    if t0['risk']: HEAD+=' Catatan: '+', '.join(t0['risk'])+'.'
else:
    HEAD='Belum ada saham yang memenuhi sinyal beli whale di hari terakhir. Menunggu lebih aman.'
cards=[]
for i,c in enumerate(SC['top'][:6]):
    run='' if c['run'] is None else f" · 5 hari {f1(c['run'])}"
    px='' if not c['px'] else f" · harga ~{n(int(c['px']))}"
    why=''.join(f'<li class="up">✔ {E(w)}</li>' for w in c['why'])
    risk=''.join(f'<li class="dn">⚠ {E(r)}</li>' for r in c['risk'])
    cards.append(f'<div class="cand{" first" if i==0 else ""}"><div class="ch"><span class="rk">#{i+1}</span><b>{c["s"]}</b><span class="sc">skor {c["score"]:.0f}</span></div><div class="s">{c["hk"]} HAKA / {c["hi"]} HAKI hari itu · nilai HAKA {idr(c["bv"])}{px}{run}</div><ul>{why}{risk}</ul></div>')
CANDS=''.join(cards) or '<p class="empty">Tidak ada kandidat.</p>'
AVOID=''.join(f'<span class="chip cs"><b>{c["s"]}</b> {E(c["risk"][0]) if c["risk"] else ""}</span>' for c in SC['avoid']) or '<span class="muted">Tidak ada.</span>'
b=SC['base']
srows=''.join(f'<tr><td>{E(x["name"])}</td><td>{x["d1"]["n"] if x["d1"] else 0}</td><td>{pc(x["d1"])}</td><td>{pc(x["d3"])}</td><td class="{"up" if x["edge"]>0 else "dn" if x["edge"]<0 else ""}">{edge_txt(x["edge"])}</td></tr>' for x in sorted(SC['signals'],key=lambda x:-x['edge']))
srows+=f'<tr class="base"><td>Semua saham yang memicu alert</td><td>{b["1"]["n"]}</td><td>{pc(b["1"])}</td><td>{pc(b["3"])}</td><td>0</td></tr>'
SIGT=f'<div class="scroll"><table><thead><tr><th>Sinyal di hari itu</th><th>n</th><th>Naik besok</th><th>Naik 3 hari</th><th>Kelebihan</th></tr></thead><tbody>{srows}</tbody></table></div>'
SRC='harga penutupan harian' if SC['src']=='close' else 'harga transaksi yang tercatat di alert (sementara, sampai harga penutupan dari Mac masuk)'
REPX.update({'HEAD':HEAD,'CANDS':CANDS,'AVOID':AVOID,'SIGT':SIGT,'SRC':SRC,'NDAYS':str(SC['ndays'])})
for k,v in REPX.items(): tpl=tpl.replace('{{'+k+'}}',v)
open(sys.argv[3],'w').write(tpl)
