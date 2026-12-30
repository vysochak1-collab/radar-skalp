import sys; sys.path[:0]=['/home/claude/scalp/ai/v3','/home/claude/scalp/ai/v2','/home/claude/scalp/ai']
import numpy as np,pandas as pd,json; from f3 import T20,V3,NM,OFF; from data import raw,N5
n1=lambda x:x/x.std(); E=[np.load(V3+f'ex_{k}.npz') for k in('A2','C2')]; Q=E[0]['Q']; Z=np.load(V3+'m20.npz'); z=sum(n1(e['N'])+n1(e['T']) for e in E); H=N5//12
c,h=Z['c'][Q],Z['h'][Q]; S=np.full((H,20),np.nan,'f4'); S[h,c]=z; G=np.full((H,20),np.nan,'f4'); G[Z['h'],Z['c']]=Z['s']*2/1e4   # σ за 4 год, частка
P=np.full((20,N5,4),np.nan,'f8'); F=np.zeros((20,H),'f4')
for i,k in enumerate(T20): X=raw(k)[0][:,:4]; f=pd.Series(X[:,3]).ffill(limit=288).values; m=np.isnan(X[:,3]); X[m]=f[m][:,None]; P[i]=X; q=np.load(V3+f'a/{k}USDT.npz')['F'][OFF:OFF+H]; F[i]=np.nan_to_num(q)/1e4
np.savez('/home/claude/scalp/ai/rr/d.npz',S=S,G=G,P=P,F=F); print(S.shape,P.shape,np.isfinite(S).sum(0),np.isnan(P[:,-200000:,3]).mean(1).round(3))
