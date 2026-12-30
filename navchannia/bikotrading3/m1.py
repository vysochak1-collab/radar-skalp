import sys; sys.path[:0]=['/home/claude/scalp/ai/v7','/home/claude/scalp/ai/v6']
import numpy as np,pandas as pd,warnings; warnings.filterwarnings('ignore')
from n1 import NAME; from st6 import cl,fee,TN,T0
f=pd.read_parquet('ft.parquet').reset_index(drop=True); g=np.load('grid.npy',mmap_mode='r'); f['t']=pd.to_datetime(T0+(f.e.values+1)*300000,unit='ms'); f['yr']=f.t.dt.year; f['wk']=(f.e//2016).astype(int); f['cost']=5e-4+2*fee[f.coin.astype(int)]
SM=[1,.5,.75,1.5,2.]; TK=['1','1.5','2','3','5','8','∞']; BE=['—','1R','2R']
def nm(i): return f'{NAME[(i//10)/10]} {TN[int(i%10)]}'
# id = s*10+tf; s може бути дробовим (1.5 → 15)
def name(i): i=int(i); return f"{NAME[i//10/1 if 0 else (i//10 if i//10 in NAME else i//10)]} {TN[i%10]}"
def label(r): return f'{NAME[r.s]} {TN[int(r.tf)]}'
if __name__=='__main__':
    print('ВИХОДИ: сітка стоп×тейк×беззбиток. Підбір за 2021–2023, перевірка 2024, іспит 2025–26. R — від базового стопа, ризик вирівняно')
    rows=[]
    for i,x in f.groupby('id'):
        if len(x)<250: continue
        G=np.asarray(g[x.index.values],dtype='f8'); c=x.cost.values[:,None,None,None]; rk=(x.risk.values[:,None]*np.array(SM))[:,:,None,None]; V=np.clip((G-c)/rk,-3,30); tr=(x.yr<=2023).values; va=(x.yr==2024).values; te=(x.yr>=2025).values
        if tr.sum()<80 or te.sum()<40: continue
        m=np.nanmean(V[tr],0); sd=np.nanstd(V[tr],0); sc=m/sd; b=np.unravel_index(np.nanargmax(sc),sc.shape); L=label(x.iloc[0]); q=V[(slice(None),)+b]; d=V[:,0,3,0]
        t=cl(np.nan_to_num(q[~tr]),x.wk.values[~tr])[1]; rows.append((L,len(x),d[tr].mean(),d[va].mean(),d[te].mean(),q[tr].mean(),q[va].mean(),q[te].mean(),t))
        print(f'{L:44s} n{len(x):6d} базово {d[tr].mean():+.2f}/{d[va].mean():+.2f}/{d[te].mean():+.2f} → стоп×{SM[b[0]]} тейк {TK[b[1]]}R БЗ {BE[b[2]]}: {q[tr].mean():+.2f}/{q[va].mean():+.2f}/{q[te].mean():+.2f} t(24–26) {t:+.1f} | до +1R дійшли {(x.mfe>=1).mean():.0%}, до 3R {(x.mfe>=3).mean():.0%}; програшні спершу були ≥+1R: {(x.mfe[d<0]>=1).mean():.0%}')
