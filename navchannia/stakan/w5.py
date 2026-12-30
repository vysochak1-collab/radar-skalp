import numpy as np,numba as nb,pandas as pd,glob
a=pd.concat([pd.read_parquet('w1.parquet'),pd.read_parquet('w4.parquet')]); seen=set(open('seen.txt').read().split())
a=a[(a.typ==4)&(a.age>=600)&(a.k>=30)]; print('подій',len(a))
@nb.njit(cache=True)
def tr(x,i,sd,st,tk,H,mk):
    n=len(x); en=x[i,6] if sd>0 else x[i,5]; j0=i
    if mk>0:  # лімітка на вхід: чекаємо до 60 с повернення на свій бік
        en=x[i,5] if sd>0 else x[i,6]; ok=False
        for q in range(i+1,min(i+60,n)):
            if (sd>0 and x[q,1]>0 and x[q,3]>0 and x[q,3]<en*(1-1e-5)) or (sd<0 and x[q,2]>en*(1+1e-5)): ok=True;j0=q;break
        if not ok: return np.nan
    for q in range(j0+1,min(j0+H,n)):
        lo=x[q,1] if sd>0 else x[q,4]; hi=x[q,2] if sd>0 else x[q,3]
        if sd*(lo/en-1)<=-st: return min(-st,sd*(lo/en-1))*1e4
        if sd*(hi/en-1)>=tk: return tk*1e4
    q=min(j0+H,n-1); return sd*((x[q,5] if sd>0 else x[q,6])/en-1)*1e4
P=[(s,t,H,m) for m in(0,1) for H in(1800,7200) for s in(.003,.006,.01) for t in(.003,.006,.012,.02)]
R=[]
for (c,d),z in a.groupby(['c','d']):
    x=np.load(f'out/{c}_{d}.npz')['x'].astype('f8')
    for r in z.itertuples(): R.append((c,d,f'{c}_{d}.npz' in seen)+tuple(tr(x,int(r.i),-r.sd,*p) for p in P))
R=pd.DataFrame(R); R.to_parquet('w5.parquet') if 0 else None
def st(v,d): v,d=v[~np.isnan(v)],d[~np.isnan(v)]; g=pd.DataFrame({'v':v-v.mean(),'d':d}).groupby('d').v.sum(); return v.mean(),v.mean()/(np.sqrt((g**2).sum())/len(v)),len(v),(v>0).mean()
s=R[2].values.astype(bool)
for j,p in enumerate(P):
    v=R[3+j].values.astype(float); A=st(v[s],R[1].values[s]); B=st(v[~s],R[1].values[~s]); print('лімітка' if p[3] else 'ринок ',f'H{p[2]//60:4d}хв стоп{p[0]:.1%} тейк{p[1]:.1%} | перші {A[0]:+6.1f} t{A[1]:+.1f} n{A[2]} | нові {B[0]:+6.1f} t{B[1]:+.1f} n{B[2]} плюсових {B[3]:.0%}')
