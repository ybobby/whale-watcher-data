import json,collections,sys,re,datetime as dt
A=[json.loads(l) for l in open(sys.argv[1])]
def wib(s): return dt.datetime.fromisoformat(s.replace('Z','+00:00'))+dt.timedelta(hours=7)
al=[];_seen=set();dup=0
for e in A:
    if e['type']!='alert' or e.get('dryRun'): continue
    k=(e['at'][:10],e['symbol'],e['kind'],tuple(e['detail']))
    if k in _seen: dup+=1; continue
    _seen.add(k); al.append(e)
_fs=set();_A=[]
for e in A:
    if e['type']=='whale-follow':
        k=(e['at'][:10],e.get('symbol'),e.get('text'))
        if k in _fs: continue
        _fs.add(k)
    _A.append(e)
A=_A
def val(txt):
    m=re.search(r'Rp ([\d.,]+) (jt|M|bn)',txt)
    if not m: return 0
    x=float(m.group(1).replace(',',''));return x*1e6 if m.group(2)=='jt' else x*1e9
out={}
days=sorted({wib(e['at']).date().isoformat() for e in al})
kinds=['whale','absorption','book-imbalance','wall-change','band-approach','floor-locked','value-surge']
pd={d:collections.Counter() for d in days}
for e in al: pd[wib(e['at']).date().isoformat()][e['kind']]+=1
out['perDay']=[{'day':d,**{k:pd[d][k] for k in kinds}} for d in days]
W=[e for e in al if e['kind']=='whale']
def dirn(e):
    h=e['headline']
    return 'buy' if 'aggressor buy' in h else 'sell' if 'aggressor sell' in h else 'two'
def wv(e):
    f=e.get('facts')
    if f: return f['buyValue'],f['sellValue']
    v=val(e['detail'][0]); d=dirn(e)
    return (v,0) if d=='buy' else (0,v) if d=='sell' else (v/2,v/2)
wd={d:collections.Counter() for d in days}
sym=collections.defaultdict(lambda:{'n':0,'buy':0,'sell':0,'nb':0,'ns':0})
hours=collections.Counter()
for e in W:
    d=wib(e['at']); wd[d.date().isoformat()][dirn(e)]+=1
    b,s=wv(e); S=sym[e['symbol'].split(':')[0]]
    S['n']+=1;S['buy']+=b;S['sell']+=s;S['nb']+=dirn(e)=='buy';S['ns']+=dirn(e)=='sell'
    hours[d.strftime('%H:')+('00' if d.minute<30 else '30')]+=1
# whale-follow adds value
for e in A:
    if e['type']=='whale-follow' and e.get('facts'):
        S=sym[e.get('symbol') or '?'];S['buy']+=e['facts']['buyValue'];S['sell']+=e['facts']['sellValue'];S['fol']=S.get('fol',0)+1
out['whaleDay']=[{'day':d,**{k:wd[d][k] for k in ['buy','sell','two']}} for d in days]
out['hours']=sorted(hours.items())
top=sorted(sym.items(),key=lambda x:-x[1]['n'])[:15]
out['topWhale']=[{'s':k,**v} for k,v in top]
net=sorted(sym.items(),key=lambda x:-(x[1]['buy']-x[1]['sell']))
out['netBuy']=[{'s':k,'net':v['buy']-v['sell'],'n':v['n']} for k,v in net[:10]]
out['netSell']=[{'s':k,'net':v['buy']-v['sell'],'n':v['n']} for k,v in net[-10:][::-1]]
AB=[e for e in al if e['kind']=='absorption']
ab=collections.defaultdict(lambda:{'offer':0,'bid':0,'val':0})
for e in AB:
    s=ab[e['symbol']]; k='offer' if 'offer' in e['headline'] else 'bid'; s[k]+=1; s['val']+=val(e['detail'][0])
out['absorb']=[{'s':k,**v} for k,v in sorted(ab.items(),key=lambda x:-(x[1]['offer']+x[1]['bid']))[:12]]
out['absTot']={'offer':sum(v['offer'] for v in ab.values()),'bid':sum(v['bid'] for v in ab.values())}
abd={d:collections.Counter() for d in days}
for e in AB: abd[wib(e['at']).date().isoformat()]['offer' if 'offer' in e['headline'] else 'bid']+=1
out['absDay']=[{'day':d,'offer':abd[d]['offer'],'bid':abd[d]['bid']} for d in days]
fl=collections.Counter(e['symbol'] for e in al if e['kind']=='floor-locked')
out['floor']=fl.most_common(10)
out['kpi']={'alerts':len(al),'sent':sum(e['delivered']=='sent' for e in al),'logonly':sum(e['delivered']=='log-only' for e in al),
 'whale':len(W),'buy':sum(dirn(e)=='buy' for e in W),'sell':sum(dirn(e)=='sell' for e in W),'two':sum(dirn(e)=='two' for e in W),
 'symbols':len({e['symbol'] for e in al}),'whaleSymbols':len(sym),'days':len(days),'first':days[0],'last':days[-1],
 'follow':sum(1 for e in A if e['type']=='whale-follow'),'lastAt':wib(al[-1]['at']).strftime('%Y-%m-%d %H:%M'),
 'buyVal':sum(v['buy'] for v in sym.values()),'sellVal':sum(v['sell'] for v in sym.values()),
 'dup':dup,'sev':collections.Counter(e['severity'] for e in al)}
out['passes']=sum(1 for e in A if e['type']=='pass');out['passFail']=sum(1 for e in A if e['type']=='pass-failed')
json.dump(out,open(sys.argv[2],'w'),indent=1,default=str)
print(json.dumps(out['kpi'],default=str));print(out['perDay'][:3]);print(out['topWhale'][:5]);print(out['netBuy'][:3],out['netSell'][:3]);print(out['hours']);print(out['absorb'][:4],out['absTot'])

# ---------------- studi harga, breakdown harian, kesimpulan ----------------
import os as _os
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import study
day_sym = collections.defaultdict(lambda: collections.Counter())
dayval = collections.defaultdict(lambda: collections.Counter())
for e in W:
    d = wib(e['at']).date().isoformat(); s = e['symbol']; b, v = wv(e)
    k = dirn(e)
    if k == 'buy': day_sym[(s, d)]['buy'] += 1
    elif k == 'sell': day_sym[(s, d)]['sell'] += 1
    dayval[(s, d)]['bv'] += b; dayval[(s, d)]['sv'] += v
for e in AB:
    d = wib(e['at']).date().isoformat()
    day_sym[(e['symbol'], d)]['absOffer' if 'offer' in e['headline'] else 'absBid'] += 1
prices_path = sys.argv[3] if len(sys.argv) > 3 else _os.path.join(_os.path.dirname(sys.argv[1]), 'prices.csv')
prices = study.load_prices(prices_path)
out['study'] = study.run(prices, day_sym) if prices else []
out['studyConc'] = study.conclusions(out['study']) if prices else []
out['pricesLast'] = max((v[-1][0] for v in prices.values()), default=None)
out['priceSymbols'] = len(prices)
# streak dari log saja (kalender = hari yang ada di log)
cal = [d for d in days if d >= study.START]
syms = {s for s, _ in day_sym}
streaks = []
for s in syms:
    nb = ns = 0
    for d in cal:
        c = day_sym.get((s, d), {})
        b, x = c.get('buy', 0), c.get('sell', 0)
        nb = nb + 1 if b > x else 0
        ns = ns + 1 if x > b else 0
    if nb >= 2: streaks.append({'s': s, 'dir': 'HAKA', 'n': nb})
    if ns >= 2: streaks.append({'s': s, 'dir': 'HAKI', 'n': ns})
out['streaks'] = sorted(streaks, key=lambda r: (-r['n'], r['dir'], r['s']))
# breakdown harian
seen_before = set(); daily = []
for d in days:
    ws = [e for e in W if wib(e['at']).date().isoformat() == d]
    per = collections.defaultdict(lambda: {'b': 0, 's': 0, 'bv': 0.0, 'sv': 0.0})
    for e in ws:
        p = per[e['symbol']]; k = dirn(e)
        p['b'] += k == 'buy'; p['s'] += k == 'sell'
    for (s, dd), v in dayval.items():
        if dd == d: per[s]['bv'] = v['bv']; per[s]['sv'] = v['sv']
    top = sorted(per.items(), key=lambda x: -(x[1]['b'] + x[1]['s']))[:6]
    new = sorted({e['symbol'] for e in ws} - seen_before)
    seen_before |= {e['symbol'] for e in ws}
    abd = collections.Counter()
    for e in AB:
        if wib(e['at']).date().isoformat() == d: abd[(e['symbol'], 'offer' if 'offer' in e['headline'] else 'bid')] += 1
    flo = sorted({e['symbol'] for e in al if e['kind'] == 'floor-locked' and wib(e['at']).date().isoformat() == d})
    ara = sorted({e['symbol'] for e in al if e['kind'] == 'band-approach' and 'ARA' in e['headline'] and wib(e['at']).date().isoformat() == d})
    nb = sum(dirn(e) == 'buy' for e in ws); ns = sum(dirn(e) == 'sell' for e in ws)
    hrs = collections.Counter(wib(e['at']).hour for e in ws)
    daily.append({'day': d, 'whale': len(ws), 'buy': nb, 'sell': ns,
        'buyVal': sum(p['bv'] for p in per.values()), 'sellVal': sum(p['sv'] for p in per.values()),
        'top': [{'s': s, 'b': v['b'], 'sx': v['s'], 'bv': v.get('bv',0), 'sv': v.get('sv',0)} for s, v in top], 'newCount': len(new), 'new': new[:12],
        'absOffer': [s for (s, k), c in abd.most_common() if k == 'offer'][:5],
        'absBid': [s for (s, k), c in abd.most_common() if k == 'bid'][:5],
        'floor': flo, 'ara': ara[:8], 'peakHour': hrs.most_common(1)[0][0] if hrs else None,
        'alerts': sum(1 for e in al if wib(e['at']).date().isoformat() == d)})
out['daily'] = daily
import os as _os
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import proxy as _px
out['proxy'] = _px.run(sys.argv[1])
import score as _sc
out['score'] = _sc.run(sys.argv[1], prices_path)
import insight as _ins
out['insight'] = _ins.run(sys.argv[1], prices_path)
json.dump(out, open(sys.argv[2], 'w'), indent=1, default=str)
