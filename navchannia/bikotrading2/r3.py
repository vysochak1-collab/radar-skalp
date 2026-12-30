import sys; sys.path[:0]=['/home/claude/scalp/ai/v6','/home/claude/scalp/ai/v5']
from razom import *
import importlib.util
sp=importlib.util.spec_from_file_location('strk','/home/claude/scalp/ai/v6/strk.py'); K=importlib.util.module_from_spec(sp); sp.loader.exec_module(K)
def push():
    A=[]
    for ci,k in enumerate(TM):
        M=mexc(k); X=M['P'][:,:5]; ok=np.isfinite(X[:,3]); a=int(np.argmax(ok)); f=pd.Series(X[:,3]).ffill().values; z=~ok; X=X.copy(); X[z,:4]=f[z][:,None]; X[np.isnan(X[:,4]),4]=0; s=-(-a//4)*4; n=(len(X)-s)//4; w=X[s:s+4*n].reshape(n,4,5); o,h,l,c,v=w[:,0,0].copy(),w[:,:,1].max(1),w[:,:,2].min(1),w[:,-1,3].copy(),w[:,:,4].sum(1)
        q5=pd.Series(np.load(f'/home/claude/scalp/k5/oi_{K.T20[ci] if K.T20[ci]!="1000PEPE" else "1000PEPE"}.npy')[:,0].astype('f8')).where(lambda x:x>0).ffill(limit=24).values
        for sd,(O,H,L,C) in((1,(o,h,l,c)),(-1,(1/o,1/l,1/h,1/c))):
            aa=K.base(h,l,c,v,v)[0]
            for e in K.swing(O,H,L,C,v,v*0+1.,v*0+1.,1.):
                if e[0]!=3.: continue
                i=int(e[1]); hh=s+i*4+3; e5=(hh+1)*12-1; m=int(e[7]); g=q5[e5]/q5[e5-m*48]-1 if e5<len(q5) and e5-m*48>=0 else np.nan
                lvl=C[i]/(1+e[6]/100); lvl=lvl if sd>0 else 1/lvl; A.append((hh,ci,float(sd),e[2] if sd>0 else 1/e[2],m,e[5],lvl,c[i],e[8],g,e[9],l[i-5:i+1].min()-.1*aa[i] if sd>0 else h[i-5:i+1].max()+.1*aa[i]))
    return pd.DataFrame(A,columns='h c sd base m volr level close w g tr six'.split())
F='/home/claude/scalp/ai/v6/push2.parquet'
if os.path.exists(F): PU=pd.read_parquet(F)
else: PU=push(); PU.to_parquet(F)
PU=PU[PU.h<SH-1]
def mk(x,stop):   # stop: 'base' або частка
    x=x.copy(); x['stop']=x.six if stop=='six' else x.base if stop=='base' else x.close*(1-x.sd*stop); x['touch']=3; return x[EV.columns].sort_values(['h','volr'],ascending=[True,False]).reset_index(drop=True)
