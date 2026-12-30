from str import *
def cl(v,w): b=np.bincount(w-w.min(),v); m=np.bincount(w-w.min()); u=v.mean(); return u,u/(((b-u*m)**2).sum()**.5/len(v)+1e-12)
fee=np.zeros(20)
for k,f in (('BTC',1),('ETH',3),('XRP',2),('ZEC',4),('TAO',2),('DOGE',1),('LINK',1),('AVAX',2),('1000PEPE',2),('ENA',2),('WLD',2)): fee[T20.index(k)]=f/1e4
d=pd.read_parquet('ev6.parquet').reset_index(drop=True); d['t']=pd.to_datetime(T0+(d.e.values+1)*300000,unit='ms'); d['yr']=d.t.dt.year; d['wk']=(d.e//2016).astype(int); d['coin']=d.coin.astype(int)
d['cost']=5e-4+2*fee[d.coin]; d=d[(d.risk>.0005)&(d.risk<.5)]; TN=['5хв','15хв','30хв','1год','4год']
def net(x,c): return ((x[c]-x.cost)/(x.risk if c[0]=='r' else x.pct)).values     # у R
def row(x,c):
    v=net(x,c); ok=np.isfinite(v); x=x[ok]; v=np.clip(v[ok],-3,60); o=(x.yr<2025).values
    if o.sum()<25 or (~o).sum()<15: return None
    a=cl(v[o],x.wk.values[o]); b=cl(v[~o],x.wk.values[~o]); return len(v),(v>0).mean(),*a,*b,cl(v,x.wk.values)[1]
