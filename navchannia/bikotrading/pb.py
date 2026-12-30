import os,sys; sys.path.insert(0,'/home/claude/scalp/ai/rr'); os.chdir('/home/claude/scalp/ai/rr'); exec(open('d2.py').read().split("g=lambda")[0]); os.chdir('/home/claude/scalp/ai/v5')
import pandas as pd,itertools
HH=P.shape[1]//12; CL=__import__('pandas').DataFrame(P[:,11::12,3].T).ffill().values.T.copy(); FEEB=FEE.copy(); W=np.load('/home/claude/scalp/ai/rr/d.npz')['F']; W=np.nan_to_num(W).astype('f8')
def don(q,n):   # мінімум/максимум останніх n свічок ТФ на кожну годину (лише закриті свічки)
    lo=np.full((20,HH),np.nan); hi=lo.copy()
    for c in range(20):
        L=np.nanmin(P[c,:,2].reshape(-1,12),1); H_=np.nanmax(P[c,:,1].reshape(-1,12),1) if True else 0
        lo[c]=pd.Series(L).rolling(n*q,min_periods=1).min(); hi[c]=pd.Series(H_).rolling(n*q,min_periods=1).max()
    return lo,hi
np.seterr(all='ignore'); import warnings; warnings.filterwarnings('ignore')
DON={(q,n):don(q,n) for q in(4,24) for n in(20,)}
@nb.njit(cache=True)
def bb(P,W,CL,FEE,slip,ev,h0,h1,risk,take,donm,L4,H4,L1,H1,hold4,hold1,slots,same,ltot,lpos):
    """ev: година, монета, бік, стоп, ТФ(0=4г,1=1д); впорядковані. Рахунок із переоцінкою щогодини."""
    nc=20; eq=1.; E=np.ones(h1-h0); X=np.zeros((h1-h0,3)); qty=np.zeros(nc);ent=np.zeros(nc);sd=np.zeros(nc);st=np.zeros(nc);t0=np.zeros(nc,np.int64);tf=np.zeros(nc,np.int64);R=np.zeros(nc);pn=np.zeros(nc);ref=np.zeros(nc); T=[]; k=0
    while k<len(ev) and ev[k,0]<h0: k+=1
    for h in range(h0,h1):
        for c in range(nc):
            if qty[c]==0: continue
            s=sd[c]; px=np.nan
            for j in range(h*12,h*12+12):
                lo=P[c,j,2 if s>0 else 1]; hi=P[c,j,1 if s>0 else 2]
                if s*(lo-st[c])<=0: px=st[c] if s*(P[c,j,0]-st[c])>0 else P[c,j,0]; break
                if take>0 and s*(hi-ent[c])>=take*R[c]: px=ent[c]+s*take*R[c]; break
            if px==px: r=s*(px-ent[c])*qty[c]-qty[c]*px*(slip/2+FEE[c]); eq+=r; pn[c]+=r; T.append((h,c,s,pn[c],h-t0[c],tf[c],ref[c])); qty[c]=0; continue
            f=s*W[c,h]*qty[c]*CL[c,h]; eq-=f; pn[c]-=f
            hold=hold4 if tf[c]==0 else hold1
            if h-t0[c]>=hold: px=CL[c,h]; r=s*(px-ent[c])*qty[c]-qty[c]*px*(slip/2+FEE[c]); eq+=r; pn[c]+=r; T.append((h,c,s,pn[c],h-t0[c],tf[c],ref[c])); qty[c]=0; continue
            if donm:
                if tf[c]==0 and h%4==3: z=L4[c,h] if s>0 else H4[c,h]
                elif tf[c]==1 and h%24==23: z=L1[c,h] if s>0 else H1[c,h]
                else: z=st[c]
                if s*(z-st[c])>0: st[c]=z
        fl=0.;tot=0.;n=0;ns=0
        for c in range(nc):
            if qty[c]>0: fl+=sd[c]*(CL[c,h]-ent[c])*qty[c]; tot+=CL[c,h]*qty[c]; n+=1; ns+=int(sd[c])
        V=eq+fl; E[h-h0]=V; X[h-h0,0]=tot/V; X[h-h0,1]=n; X[h-h0,2]=ns
        if V<.05: E[h-h0:]=V; break
        while k<len(ev) and ev[k,0]<=h:
            c=int(ev[k,1]); s=ev[k,2]; S0=ev[k,3]; f_=int(ev[k,4]); k+=1
            if ev[k-1,0]<h or qty[c]>0 or n>=slots: continue
            m=0
            for z in range(nc):
                if qty[z]>0 and sd[z]==s: m+=1
            if m>=same: continue
            p=CL[c,h]; d=s*(p-S0)/p
            if not d>.003: continue
            N=min(risk*V/d,lpos*V,ltot*V-tot)
            if N<.05*V*min(1.,risk*20): continue
            qty[c]=N/p; ent[c]=p; sd[c]=s; st[c]=S0; t0[c]=h; tf[c]=f_; R[c]=abs(p-S0); co=N*(slip/2+FEE[c]); eq-=co; pn[c]=-co; ref[c]=V; tot+=N; n+=1
    return E,X,T
d=pd.read_parquet('ev.parquet'); d=d[(d.type==1)&(d.tf>=3)].copy(); d['h']=(d.e+1)//12-1; Sx=np.full((HH,20),np.nan); Sx[:len(S)]=S; d['z']=Sx[d.h.values,d.coin.astype(int).values]*d.sd.values; d=d.sort_values(['h','volr'],ascending=[True,False])
FL={'усі':lambda d:d.volr>0,'обсяг x2':lambda d:d.volr>=2,'2+ дотики':lambda d:d.touch>=2,'обсяг x2 або 2+ дотики':lambda d:(d.volr>=2)|(d.touch>=2),'обсяг x2 і 2+ дотики':lambda d:(d.volr>=2)&(d.touch>=2)}
EXI={'тейк 3R':dict(take=3.,donm=False,hold4=400,hold1=720),'тейк 5R':dict(take=5.,donm=False,hold4=400,hold1=720),'без тейка':dict(take=0.,donm=False,hold4=400,hold1=720),'ковзний 20':dict(take=0.,donm=True,hold4=1200,hold1=2400)}
def bk(m,ex,risk=.01,h0=0,h1=None,slots=8,same=6,ltot=4.,lpos=1.):
    q=d[m]; ev=np.c_[q.h,q.coin,q.sd,q.stop,q.tf-3].astype('f8'); a=EXI[ex]; h1=h1 or HH-2
    return bb(P,W,CL,FEE,SLIP,ev,h0,h1,risk,a['take'],a['donm'],DON[4,20][0],DON[4,20][1],DON[24,20][0],DON[24,20][1],a['hold4'],a['hold1'],slots,same,ltot,lpos)
def st2(E,h0,ys):
    o=[]
    for n,a,b in ys: e=E[YH[a]-h0:min(YH[b]-h0,len(E))]; o.append((n,*stat(e)))
    return o
fm=lambda o:' | '.join(f'{n}: {100*c:+.0f}%/рік просадка {100*q:.0f}% Шарп {s:.2f}' for n,c,q,s in o)
P1=[('21–22',2021,2023),('23–24',2023,2025),('25–26',2025,2027)]
