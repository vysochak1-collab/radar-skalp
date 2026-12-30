"""Те саме, що o1, але рівно на тих даних, які має телефон: свічки MEXC, дельта спота Binance, OI Binance, фандинг."""
from o1 import *
import io,contextlib
sys.path[:0]=['/home/claude/scalp/ai/v3','/home/claude/scalp/ai/v2','/home/claude/scalp/ai']
import os; cw=os.getcwd(); from f3 import mexc,T20 as TM; os.chdir(cw)
PM=D['P']; z0=time.time(); W=[mexc(k) for k in TM]; n=min(len(w['P']) for w in W); n=min(n,PM.shape[1]//12); print('годин',n,W[2]['fund'][~np.isnan(W[2]['fund'])][:5],W[2]['spot'][30000],W[2]['met'][30000,0])
HX=[]; 
for w in W:
    p=w['P'][:n]; q=w['spot'][:n]; HX.append((p[:,0],p[:,1],p[:,2],p[:,3],p[:,4],np.where(q[:,4]>0,(2*q[:,5]-q[:,4])/np.where(q[:,4]>0,q[:,4],1),np.nan)*1.,np.exp(w['met'][:n,0]) if len(w['met'])>=n else np.r_[np.exp(w['met'][:,0]),np.full(n-len(w['met']),np.nan)]))
np.savez('pw.npz',**{f'w{i}_{j}':np.asarray(a) for i,x in enumerate(HX) for j,a in enumerate(x)},**{f's{i}':W[i]['spot'][:n,4:6] for i in range(20)},**{f'f{i}':W[i]['fund'][:n] for i in range(20)})
print([int(np.argmax(np.isfinite(x[3]))) for x in HX],[round(float(np.mean(np.isfinite(x[5][-8000:]))),2) for x in HX])
