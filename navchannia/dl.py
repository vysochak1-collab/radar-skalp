import requests,numpy as np,time,sys,zipfile,io,datetime as dt
sys.path.insert(0,'/home/claude/scalp/ai'); from data import COINS,G0
from concurrent.futures import ThreadPoolExecutor as T
S=requests.Session(); S.mount('https://',requests.adapters.HTTPAdapter(pool_maxsize=16)); NOW=int(time.time())//3600*3600; N=(NOW-G0)//3600
def js(u):
    for k in range(5):
        try:
            r=S.get(u,timeout=25)
            if r.status_code==200: return r.json()
            if r.status_code in(429,510): time.sleep(2+2*k)
        except Exception: time.sleep(1+k)
    return None
def idx(c):
    X=np.full(N,np.nan); s=c.replace('1000','')
    for a in range(G0,NOW,2000*3600):
        d=(js(f'https://contract.mexc.com/api/v1/contract/kline/index_price/{s}_USDT?interval=Min60&start={a}&end={a+1999*3600}') or {}).get('data') or {}
        if d.get('time'): j=(np.array(d['time'])-G0)//3600; m=(j>=0)&(j<N); X[j[m]]=np.array(d['close'],float)[m]
        time.sleep(.1)
    np.save(f'd/idx_{c}.npy',X); return c,round(np.isfinite(X).mean(),3)
def perp(c):   # свіжі свічки MEXC дотепер
    X=np.full((N,5),np.nan); s=c.replace('1000','')
    for a in range(G0,NOW,2000*3600):
        d=(js(f'https://contract.mexc.com/api/v1/contract/kline/{s}_USDT?interval=Min60&start={a}&end={a+1999*3600}') or {}).get('data') or {}
        if d.get('time'):
            j=(np.array(d['time'])-G0)//3600; m=(j>=0)&(j<N)
            for q,n in enumerate(('open','high','low','close','vol')): X[j[m],q]=np.array(d[n],float)[m]
        time.sleep(.1)
    np.save(f'd/mx_{c}.npy',X); return c
def gate(c):
    s=c.replace('1000',''); X=np.full((N,8),np.nan)
    for a in range(NOW-179*86400,NOW,1900*3600):
        for o in js(f'https://api.gateio.ws/api/v4/futures/usdt/contract_stats?contract={s}_USDT&interval=1h&from={a}&limit=1900') or []:
            j=(o['time']-G0)//3600
            if 0<=j<N: X[j]=[o['open_interest']]+[float(o.get(k) or np.nan) for k in('lsr_account','top_lsr_account','top_lsr_size','lsr_taker')]+[float(o.get('long_liq_usd') or 0),float(o.get('short_liq_usd') or 0),float(o.get('open_interest_usd') or np.nan)]
        time.sleep(.2)
    np.save(f'd/gate_{c}.npy',X); return c,int(np.isfinite(X[:,0]).sum())
with T(3) as p:
    print(list(p.map(idx,COINS)),flush=True); print(list(p.map(perp,COINS)),flush=True); print(list(p.map(gate,COINS)),flush=True)
for c in('BTC','ETH'):
    X=np.full(N,np.nan); e=NOW*1000
    while e>1609459200000:
        r=js(f'https://www.deribit.com/api/v2/public/get_volatility_index_data?currency={c}&start_timestamp={max(1609459200000,e-999*3600000)}&end_timestamp={e}&resolution=3600'); D=r['result']['data'] if r else []
        for q in D:
            j=(q[0]//1000-G0)//3600
            if 0<=j<N: X[j]=q[4]
        e-=999*3600000
    np.save(f'd/dvol_{c}.npy',X); print('dvol',c,np.isfinite(X).mean(),flush=True)
X=np.full(N,np.nan)
for q in js('https://api.alternative.me/fng/?limit=0')['data']:
    j=(int(q['timestamp'])-G0)//3600
    if j+24>0: X[max(j,0):max(j+24,0)]=float(q['value'])
np.save('d/fng.npy',X); print('fng',np.isfinite(X).mean())
# фандинг FET + свіжі дні метрик
B='https://data.binance.vision/data/futures/um/monthly/fundingRate'; F=[]
for y in range(2023,2027):
    for m in range(1,13):
        r=S.get(f'{B}/FETUSDT/FETUSDT-fundingRate-{y}-{m:02d}.zip',timeout=20)
        if r.status_code==200:
            z=zipfile.ZipFile(io.BytesIO(r.content)); F+=[[float(l.split(',')[0]),float(l.split(',')[2])] for l in z.open(z.namelist()[0]).read().decode().splitlines()[1:]]
np.save('/home/claude/scalp/k5/f_FET.npy',np.array(F)); print('FET фандинг',len(F),N)
