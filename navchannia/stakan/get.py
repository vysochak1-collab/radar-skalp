import sys,subprocess as sp,json,numpy as np,os,datetime as dt,io
w=int(sys.argv[1]); C='SOL XRP DOGE LINK AVAX SUI ADA 1000PEPE NEAR LTC'.split(); D=[dt.date(2024,1,4)+dt.timedelta(12*i) for i in range(91)]
D=D[0::4]+D[2::4]+D[1::2]; jobs=[(d,c) for d in D for c in C]
for j,(d,c) in enumerate(jobs):
    if j%2!=w: continue
    o=f'out/{c}_{d}.npz'
    if os.path.exists(o): continue
    s=c+'USDT'; z=f'raw/{w}.zip'; ok=0
    for k in(('ob200','ob500') if d>=dt.date(2025,8,1) else ('ob500','ob200')):
        r=sp.run(['curl','-s','-f','-m','200','-o',z,f'https://quote-saver.bycsi.com/orderbook/linear/{s}/{d}_{s}_{k}.data.zip'])
        if r.returncode==0: ok=1; break
    if not ok: print('нема',c,d,flush=True); continue
    try:
        h=sp.run(f'unzip -p {z} | head -1',shell=True,capture_output=True).stdout; J=json.loads(h)['data']; P=sorted({float(x[0]) for x in J['b']+J['a']}); dec=max(len(x[0].split('.')[1]) if '.' in x[0] else 0 for x in J['b']); df=np.diff(P); tick=round(float(np.min(df[df>1e-12])),10)
        sp.run(f"curl -s -m 200 https://public.bybit.com/trading/{s}/{s}{d}.csv.gz | zcat | tail -n +2 | awk -F, '{{print $1\",\"($3==\"Buy\"?1:-1)\",\"$4\",\"$5}}' | sort -t, -k1,1n -S 300M > raw/tr{w}.csv; unzip -p {z} | ./ob {tick} raw/tr{w}.csv raw/o{w}.bin",shell=True)
        x=np.fromfile(f'raw/o{w}.bin','f4').reshape(-1,44); np.savez_compressed(o,x=x,tick=tick); print(c,d,len(x),tick,round((x[:,7]+x[:,8]).sum()/1e6),flush=True)
    except Exception as e: print('збій',c,d,e,flush=True)
