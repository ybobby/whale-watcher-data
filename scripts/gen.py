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
whaleChart=stacked(D['whaleDay'],['buy','sell','two'],wc,wl,notes={'2026-11-30':'ambang final'})
# per day all kinds folded
rows=[]
for r in D['perDay']:
    rows.append({'day':r['day'],'whale':r['whale'],'absorption':r['absorption'],'book-imbalance':r['book-imbalance'],'wall-change':r['wall-change'],'other':r['band-approach']+r['floor-locked']+r['value-surge']})
kk=['whale','absorption','book-imbalance','wall-change','other']
kc={k:f'--s{i+1}' for i,k in enumerate(kk)}
kl={'whale':'🐋 Whale','absorption':'🧽 Antrean terserap','book-imbalance':'📚 Book imbalance','wall-change':'🧱 Wall change','other':'Lainnya (ARA/ARB, ARB lock, value surge)'}
kindChart=stacked(rows,kk,kc,kl,h=260)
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
absDay=stacked(D['absDay'][4:],['offer','bid'],{'offer':'--sell','bid':'--buy'},{'offer':'Tembok jual menyerap beli kecil','bid':'Antrean beli menyerap jual kecil'},h=200)
fl=''.join(f'<li><b>{E(s)}</b><span>{c}x</span></li>' for s,c in D['floor'])
trs=''.join(f'<tr><td>{dlab(p["day"])}</td><td>{p["whale"]}</td><td>{w["buy"]}</td><td>{w["sell"]}</td><td>{p["absorption"]}</td><td>{p["book-imbalance"]}</td><td>{p["wall-change"]}</td><td>{p["band-approach"]+p["floor-locked"]+p["value-surge"]}</td></tr>' for p,w in zip(D['perDay'],D['whaleDay']))
bp=round(100*K['buy']/K['whale'])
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
for k,v in REPX.items(): tpl=tpl.replace('{{'+k+'}}',v)
open(sys.argv[3],'w').write(tpl)
