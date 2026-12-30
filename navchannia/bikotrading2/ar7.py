import sys; sys.path[:0]=['/home/claude/scalp/ai/v6','/home/claude/scalp/ai/v5','/home/claude/scalp/ai/v3']
from strk import swing,walk as wk,RR,base; from biko import T20 as TB; import glob,os,numpy as np,pandas as pd
from st6 import cl
A=[]; own=set(k+'USDT' for k in TB); R5=np.array([1.,2.,3.,5.,8.])
for f in sorted(glob.glob('/home/claude/scalp/ai/v3/a/*.npz')):
    nm=os.path.basename(f)[:-4]; z=np.load(f); X=(z['P'] if 'P' in z.files else z['S'])[:,:5].astype('f8'); ok=np.isfinite(X[:,3])&(X[:,3]>0)
    if ok.sum()<3000: continue
    a=int(np.argmax(ok)); b=len(ok)-int(np.argmax(ok[::-1])); X=X[a:b].copy(); fv=pd.Series(X[:,3]).ffill().values; q0=np.isnan(X[:,3]); X[q0,:4]=fv[q0][:,None]; X[np.isnan(X[:,4]),4]=0; q=4; s=(-a)%q; n=(len(X)-s)//q; w=X[s:s+n*q].reshape(n,q,5); o,h,l,c,v=w[:,0,0].copy(),w[:,:,1].max(1),w[:,:,2].min(1),w[:,-1,3].copy(),w[:,:,4].sum(1); lv=pd.Series(c*v).rolling(180,min_periods=30).mean().values
    for sd,(O,H,L,C) in((1,(o,h,l,c)),(-1,(1/o,1/l,1/h,1/c))):
        at=base(H,L,C,v,v)[0]
        for e in swing(O,H,L,C,v,v*0+1.,v*0+1.,1.):
            if e[0]!=3. or e[5]<1.5: continue
            i=int(e[1]); e1=s+(i+1)*q-1; r=[]; lvl=C[i]/(1+e[6]/100)
            for st in(L[i-5:i+1].min()-.1*at[i],L[i-11:i+1].min()-.1*at[i],C[i]-1.*at[i],C[i]-1.5*at[i],C[i]-2*at[i],C[i]-3*at[i],lvl-.5*at[i],e[2]):
                S=st if sd>0 else 1/st; x=wk(X[:,0],X[:,1],X[:,2],X[:,3],e1,float(sd),S,0.,.025,R5,400,80) if st>0 and st<C[i] else [np.nan]*9; k=abs(S/X[e1,3]-1); r+=[(y-.0012)/k if .003<k<.6 else np.nan for y in x[1:5]]
            A.append((nm in own,sd,e[5],a+e1,lv[i],*r))
N='6 свічок|12 свічок|1 ATR|1.5 ATR|2 ATR|3 ATR|рівень−.5ATR|уся база'.split('|')
d=pd.DataFrame(A,columns=['own','sd','vr','h','liq']+[f'{i}_{k}' for i in range(8) for k in(2,3,5,8)]); d.to_parquet('ar7.parquet'); d['wk']=(d.h//168).astype(int); d=d[d.liq>2e5]
for own in(True,False):
    for vr in(1.5,2):
        x=d[(d.own==own)&(d.vr>=vr)]; print('наші 20' if own else 'інші',f'об≥{vr}',len(x))
        for i in range(8):
            z=[]
            for k in(2,3,5,8):
                g=np.clip(x[f'{i}_{k}'].values,-3,30); o=np.isfinite(g); a=cl(g[o],x.wk.values[o]); z.append(f'{k}R {a[0]:+.2f}(t{a[1]:+.1f})')
            print(f'   {N[i]:14s}',' '.join(z))
