from biko import *; warn=np.seterr(all='ignore')
d=pd.read_parquet('ev.parquet').reset_index(drop=True); d['t']=pd.to_datetime(T0+(d.e.values+1)*300000,unit='ms'); d['yr']=d.t.dt.year; d['wk']=d.e//2016
fee=np.zeros(20); 
for k,f in (('BTC',1),('ETH',3),('XRP',2),('ZEC',4),('TAO',2),('DOGE',1),('LINK',1),('AVAX',2),('1000PEPE',2),('ENA',2),('WLD',2)): fee[T20.index(k)]=f/1e4
d['cost']=5e-4+2*fee[d.coin.astype(int)]
def cl(v,w): b=np.bincount(w-w.min(),v); m=np.bincount(w-w.min()); u=v.mean(); return u,u/(((b-u*m)**2).sum()**.5/len(v)+1e-12)
TYPE=['хибний пробій','пробій','свічка','ретест']; TN=list(TF)
d=d[(d.risk>.0005)&(d.risk<.5)]
