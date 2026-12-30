import requests,re,json,time,io,zipfile,numpy as np,sys,os
from concurrent.futures import ThreadPoolExecutor as T
S=requests.Session(); S.mount('https://',requests.adapters.HTTPAdapter(pool_maxsize=40,max_retries=3)); B='https://data.binance.vision/'
G16=1451606400; NOW=int(time.time())//3600*3600; N=(1798243200-G16)//3600   # 2016-01-01 .. 2026-12-26 00:00
def ls(p):
    o=[];m=''
    while 1:
        t=S.get(f'https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?prefix={p}&marker={m}',timeout=30).text; k=re.findall(r'<Key>([^<]+\.zip)</Key>',t); o+=k
        if '<IsTruncated>true' not in t or not re.findall(r'<Key>([^<]+)</Key>',t): return o
        m=re.findall(r'<Key>([^<]+)</Key>',t)[-1]
def rows(k):
    for _ in range(4):
        try:
            r=S.get(B+k,timeout=40)
            if r.status_code!=200: return []
            z=zipfile.ZipFile(io.BytesIO(r.content)); return [l.split(',') for l in z.open(z.namelist()[0]).read().decode().splitlines() if l[:1].isdigit()]
        except Exception: time.sleep(1)
    return []
def kl(ks,ex):
    X=np.full((N,6),np.nan,'f4')
    for R in ex.map(rows,ks):
        for q in R:
            t=int(q[0]); t=t//1000 if t>1e14 else t; j=(t//1000-G16)//3600
            if 0<=j<N: X[j]=[float(q[i]) for i in(1,2,3,4,5,9)]
    return X
if __name__=='__main__':
    bad=re.compile(r'^(USDC|TUSD|BUSD|FDUSD|DAI|EUR|GBP|AUD|PAX|USDP|USDS|SUSD|UST|USTC|USD1|AEUR|TRY|BRL|XAU|XAG|PAXG|BTCDOM|DEFI|FOOTBALL|BLUEBIRD)|(UP|DOWN|BULL|BEAR)USDT$'); P=[s for s in json.load(open('sym_futures.json')) if not bad.search(s)]; SP=set(json.load(open('sym_spot.json')))
    with T(32) as ex:
        if not os.path.exists('plan.json'):
            L=dict(zip(P,ex.map(lambda s:ls(f'data/futures/um/monthly/klines/{s}/1h/'),P))); json.dump(L,open('plan.json','w'))
        L=json.load(open('plan.json')); base=lambda s:re.sub(r'^(1000000|10000|1000|1M)','',s)
        o=sorted(L,key=lambda s:(-len(L[s]),s)); must=[x+'USDT' for x in 'BTC ETH SOL BNB XRP DOGE ADA LINK AVAX LTC DOT 1000PEPE SUI ENA ARB FET ZEC TAO NEAR WLD'.split()]; end=lambda s:L[s][-1][-11:-4] if L[s] else ''; alive=[s for s in o if s not in must and end(s)>='2026-10'][:156]; dead=[s for s in o if s not in must and '2020'<end(s)<'2026-10'][:50]; pick=must+alive+dead; json.dump(pick,open('coins200.json','w')); last={s:L[s][-1][-11:-4] for s in pick}
        print('монет',len(pick),'знятих із торгів',sum(v<'2026-10' for v in last.values()),'місяців мін/медіана',min(len(L[s]) for s in pick),sorted(len(L[s]) for s in pick)[100],flush=True)
        for i,s in enumerate(pick):
            f=f'a/{s}.npz'
            if os.path.exists(f): continue
            b=base(s); sp=ls(f'data/spot/monthly/klines/{b}/1h/') if b in SP else []; fu=ls(f'data/futures/um/monthly/fundingRate/{s}/'); d=[f'data/futures/um/daily/klines/{s}/1h/{s}-1h-2026-12-{k:02d}.zip' for k in range(1,26)] if last[s]>='2026-10' else []; ds=[f'data/spot/daily/klines/{b}/1h/{b}-1h-2026-12-{k:02d}.zip' for k in range(1,26)] if d and sp else []
            X=kl(L[s]+d,ex); Q=kl(sp+ds,ex); F=np.full(N,np.nan,'f4')
            for R in ex.map(rows,fu):
                for q in R:
                    j=(int(q[0])//1000-G16)//3600
                    if 0<=j<N: F[j]=float(q[2])*1e4
            np.savez(f,P=X,S=Q,F=F); 
            if i%20==0: print(i,s,int(np.isfinite(X[:,3]).sum()),int(np.isfinite(Q[:,3]).sum()),int(np.isfinite(F).sum()),flush=True)
    print('ГОТОВО',flush=True)
