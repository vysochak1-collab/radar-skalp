import sys; sys.path[:0]=['/home/claude/scalp/ai/v6','/home/claude/scalp/ai/v5','/home/claude/scalp/ai/v3']
from strk import swing,walk as wk,RR; from biko import scan,T20 as TB; import glob,os,numpy as np,pandas as pd
from st6 import cl
A=[]; own=set(k+'USDT' for k in TB)
for f in sorted(glob.glob('/home/claude/scalp/ai/v3/a/*.npz')):
    nm=os.path.basename(f)[:-4]; z=np.load(f); X=(z['P'] if 'P' in z.files else z['S'])[:,:5].astype('f8'); ok=np.isfinite(X[:,3])&(X[:,3]>0)
    if ok.sum()<3000: continue
    a=int(np.argmax(ok)); b=len(ok)-int(np.argmax(ok[::-1])); X=X[a:b].copy(); fv=pd.Series(X[:,3]).ffill().values; q0=np.isnan(X[:,3]); X[q0,:4]=fv[q0][:,None]; X[np.isnan(X[:,4]),4]=0; q=4; s=(-a)%q; n=(len(X)-s)//q; w=X[s:s+n*q].reshape(n,q,5); o,h,l,c,v=w[:,0,0].copy(),w[:,:,1].max(1),w[:,:,2].min(1),w[:,-1,3].copy(),w[:,:,4].sum(1); lv=pd.Series(c*v).rolling(180,min_periods=30).mean().values
    def add(kind,sd,i,st,p1,p2):
        e1=s+(i+1)*q-1; r=wk(X[:,0],X[:,1],X[:,2],X[:,3],e1,float(sd),st,0.,.025,RR,400,80); r4=wk(X[:,0],X[:,1],X[:,2],X[:,3],e1,float(sd),st,0.,.04,RR,400,80); s5=X[e1,3]*(1-sd*.025); r5=wk(X[:,0],X[:,1],X[:,2],X[:,3],e1,float(sd),s5,0.,.025,RR,400,80); A.append((nm in own,kind,sd,p1,p2,a+e1,abs(st/X[e1,3]-1),lv[i],nm,*r,r4[6],r5[3]))
    for sd,(O,H,L,C) in((1,(o,h,l,c)),(-1,(1/o,1/l,1/h,1/c))):
        for e in swing(O,H,L,C,v,v*0+1.,v*0+1.,1.):
            if e[0]==3.: add('push',sd,int(e[1]),e[2] if sd>0 else 1/e[2],e[5],e[8])
    for e in scan(o,h,l,c,v,-1.): 
        if e[0]==1. and e[2]>=2: add('brk',int(e[17]),int(e[16]),e[14],e[3],e[2])
    for e in scan(-o,-l,-h,-c,v,1.): 
        if e[0]==1. and e[2]>=2: add('brk',int(e[17]),int(e[16]),-e[14],e[3],e[2])
d=pd.DataFrame(A,columns='own kind sd vr p2 h risk liq coin r1 r2 r3 r5 rt rg m3 mt md m43 m5'.split()); d.to_parquet('ar6.parquet'); print(len(d))
