import requests,time,numpy as np
G16=1451606400; N=(1798243200-G16)//3600
for s in 'BTC ETH LTC ETC XMR ZEC DSH XRP IOT EOS NEO OMG BCHN SAN QTM EDO ETP BTG'.split():
    X=np.full((N,6),np.nan,'f4'); a=G16*1000; p='t'+s+('USD' if len(s)==3 else ':USD')
    while a<1577836800000:
        r=None
        for k in range(5):
            try: r=requests.get(f'https://api-pub.bitfinex.com/v2/candles/trade:1h:{p}/hist?limit=10000&start={a}&end=1577836800000&sort=1',timeout=40).json()
            except Exception: r=None
            if isinstance(r,list) and (not r or isinstance(r[0],list)): break
            time.sleep(15)
        if not r or not isinstance(r[0],list): break
        for q in r: j=(q[0]//1000-G16)//3600; X[j]=[q[1],q[3],q[4],q[2],q[5],np.nan]
        a=r[-1][0]+3600000; time.sleep(2.5)
        if len(r)<2: break
    np.save(f'bfx_{s}.npy',X); print(s,int(np.isfinite(X[:,3]).sum()),flush=True)
